"""DNS and infrastructure recon for domain seeds.

Hacker value: DNS records reveal the entire hosting stack.
  - MX records → email provider (Google Workspace = employee Google login)
  - SPF/DMARC → email security posture, all authorized senders
  - Nameservers → hosting provider, CDN, registrar
  - A/AAAA records → hosting IPs (pivot to other domains on same IP)
  - CNAME chains → reveals SaaS tools the company uses
  - TXT records → verification tokens for 3rd party services (Stripe, Shopify...)
  - CAA records → which CA can issue certs (identity of hosting org)
  - WHOIS data → registrant name, email (often the same person we're looking for)

This arm runs ONLY on domain seeds. It uses Google's public DNS-over-HTTPS
API (8.8.8.8/resolve) — keyless, fast, authoritative.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_DNS_API = "https://dns.google/resolve"
_WHOIS_API = "https://rdap.org/domain/"


async def _dns_query(client: Client, name: str, rtype: str) -> list[str]:
    """Query Google DoH for a record type."""
    try:
        data = await client.get_json(_DNS_API,
                                     params={"name": name, "type": rtype},
                                     timeout=6.0)
        answers = (data or {}).get("Answer") or []
        return [str(a.get("data") or "").strip() for a in answers
                if a.get("data")]
    except Exception:
        return []


def _extract_txt_services(txt_records: list[str]) -> list[tuple[str, str]]:
    """Parse TXT records for 3rd-party service verifications."""
    services = []
    patterns = [
        (r"google-site-verification=", "Google Search Console"),
        (r"v=spf1", "SPF (email sender policy)"),
        (r"MS=", "Microsoft 365 / Azure AD"),
        (r"atlassian-domain-verification=", "Atlassian / Jira"),
        (r"stripe-verification=", "Stripe"),
        (r"shopify-verification-", "Shopify"),
        (r"apple-domain-verification=", "Apple developer"),
        (r"facebook-domain-verification=", "Facebook"),
        (r"github-challenge-", "GitHub Pages"),
        (r"docusign=", "DocuSign"),
        (r"hubspot-developer-verification=", "HubSpot"),
        (r"_dmarc", "DMARC"),
        (r"_domainkey", "DKIM"),
        (r"zoho-verification=", "Zoho"),
        (r"webexdomainverification", "Cisco Webex"),
        (r"brave-ledger-verification=", "Brave Publishers"),
        (r"keybase-site-verification=", "Keybase"),
    ]
    for txt in txt_records:
        for pattern, service in patterns:
            if re.search(pattern, txt, re.IGNORECASE):
                services.append((service, txt[:80]))
                break
    return services


async def dns_recon(client: Client, seed: str) -> ModuleResult:
    """Full DNS recon for a domain seed."""
    domain = seed.strip().lower().lstrip("www.")
    if not domain or "." not in domain:
        return ModuleResult(skipped="dns_recon: not a domain")

    findings: list[Finding] = []
    base_url = "https://" + domain

    # A records (hosting IPs)
    a_records = await _dns_query(client, domain, "A")
    for ip in a_records[:4]:
        findings.append(Finding(
            kind="signal", source="dns_recon",
            title="A record: " + domain + " → " + ip,
            url=base_url,
            snippet="A record IP: " + ip,
            evidence="profile_page", tier=3,
            data={"class": "geo", "value": ip, "field": "ip"},
        ))

    # MX records (email provider)
    mx_records = await _dns_query(client, domain, "MX")
    email_providers = set()
    for mx in mx_records[:4]:
        mx_host = re.sub(r"^\d+\s+", "", mx).rstrip(".").lower()
        provider = ""
        if "google" in mx_host or "googlemail" in mx_host:
            provider = "Google Workspace"
        elif "outlook" in mx_host or "microsoft" in mx_host or "protection.outlook" in mx_host:
            provider = "Microsoft 365"
        elif "yahoo" in mx_host:
            provider = "Yahoo Mail"
        elif "zoho" in mx_host:
            provider = "Zoho Mail"
        elif "protonmail" in mx_host:
            provider = "ProtonMail"
        elif "fastmail" in mx_host:
            provider = "Fastmail"
        if provider and provider not in email_providers:
            email_providers.add(provider)
            findings.append(Finding(
                kind="signal", source="dns_recon",
                title="Email provider: " + provider,
                url=base_url,
                snippet="MX record: " + mx_host + " → " + provider,
                evidence="profile_page", tier=2,
                data={"class": "record", "value": "Email provider: " + provider,
                      "field": "employer"},
            ))
        elif mx_host:
            findings.append(Finding(
                kind="signal", source="dns_recon",
                title="MX: " + mx_host,
                url=base_url,
                snippet="MX record for " + domain,
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": "MX: " + mx_host, "field": "history"},
            ))

    # TXT records (service verifications)
    txt_records = await _dns_query(client, domain, "TXT")
    services = _extract_txt_services(txt_records)
    for service, snippet in services[:6]:
        findings.append(Finding(
            kind="signal", source="dns_recon",
            title="TXT verification: " + service,
            url=base_url,
            snippet="TXT: " + snippet,
            evidence="profile_page", tier=3,
            data={"class": "record", "value": "Uses: " + service, "field": "tech_stack"},
        ))

    # NS records (registrar/CDN)
    ns_records = await _dns_query(client, domain, "NS")
    ns_providers = set()
    for ns in ns_records[:4]:
        ns_low = ns.rstrip(".").lower()
        provider = ""
        if "cloudflare" in ns_low:
            provider = "Cloudflare"
        elif "awsdns" in ns_low or "amazonaws" in ns_low:
            provider = "AWS Route53"
        elif "google" in ns_low:
            provider = "Google Cloud DNS"
        elif "vercel" in ns_low:
            provider = "Vercel"
        elif "netlify" in ns_low:
            provider = "Netlify"
        elif "godaddy" in ns_low or "domaincontrol" in ns_low:
            provider = "GoDaddy"
        elif "namecheap" in ns_low:
            provider = "Namecheap"
        if provider and provider not in ns_providers:
            ns_providers.add(provider)
            findings.append(Finding(
                kind="signal", source="dns_recon",
                title="DNS provider: " + provider,
                url=base_url,
                snippet="NS record: " + ns_low + " → " + provider,
                evidence="profile_page", tier=3,
                data={"class": "record", "value": "DNS/hosting: " + provider,
                      "field": "tech_stack"},
            ))

    if not findings:
        return ModuleResult(error="dns_recon: no DNS records found for " + domain)
    return ModuleResult(findings=findings)
