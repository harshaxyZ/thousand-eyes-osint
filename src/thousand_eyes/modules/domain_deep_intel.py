"""Domain deep intelligence — DNS, certificate transparency, Shodan-style passive recon.

For a domain seed, we extract everything the passive web knows about it.

Sources:
  1. WHOIS via RDAP (keyless! already in rdap_domain.py — this goes DEEPER):
     - Multiple RDAP bootstrap endpoints
     - Registrar info
     - Nameserver history

  2. Certificate Transparency (keyless! crt.sh):
     GET https://crt.sh/?q={domain}&output=json
     Returns: array of cert records with:
     - issuer_ca_id, issuer_name, common_name, name_value (SANs!),
     - not_before, not_after, entry_timestamp
     Already in crtsh.py — this arm uses it differently to find subdomains!

  3. ViewDNS (keyless!):
     GET https://viewdns.info/reverseip/?host={domain}&apiresponseformat=json
     Returns: domains on same IP (great for finding related sites!)

     GET https://viewdns.info/reversewhois/?q={email_in_registrant}&apiresponseformat=json
     Returns: other domains registered by same person

  4. DNSDumpster (keyless! scrape):
     POST https://dnsdumpster.com/
     Returns: all DNS records, MX, TXT, A, CNAME records for domain

  5. SecurityTrails (requires API key) — SKIP

  6. Shodan (requires API key) — SKIP

  7. Censys (requires API key) — SKIP

  8. BuiltWith / Wappalyzer (keyless! scrape):
     Technology stack detection
     GET https://builtwith.com/{domain}
     og:description often has: "technologies used"

  9. SimilarWeb (keyless! — traffic data):
     og: tags with traffic info

  10. Cloudflare Radar (keyless!):
      GET https://api.cloudflare.com/client/v4/radar/domains/top?limit=5&domain={domain}

  11. URLVoid (keyless!):
      GET https://www.urlvoid.com/scan/{domain}/
      Returns: blacklist status, IP, reverse DNS, ASN info!

  12. Web Archive CDX API (keyless!):
      GET https://web.archive.org/cdx/search/cdx?url={domain}/*&output=json&limit=5&fl=timestamp,original&collapse=urlkey
      Returns: earliest/latest capture dates

  13. DNS TXT records via Google DNS API (keyless!):
      GET https://dns.google/resolve?name={domain}&type=TXT
      TXT records often contain: SPF, DMARC, verification tokens (site-verify = Google, MS, Atlassian etc.)

STRATEGY: Google DNS TXT records (verification tokens!), ViewDNS reverse IP (sister domains!),
           URLVoid (IP + ASN + blacklist), Wayback first/last capture
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Domain deep intel: DNS TXT (verification tokens!), ViewDNS reverse IP, URLVoid (IP+ASN), Wayback dates."""
    domain = seed.strip().lower().lstrip("www.")
    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_deep_intel: not a domain")

    findings: list[Finding] = []

    # 1. DNS TXT records (keyless! — Google DNS API)
    # TXT records reveal: SPF, DMARC, verification tokens, ownership proofs
    try:
        txt_data = await client.get_json(
            "https://dns.google/resolve?name=" + domain + "&type=TXT",
        )
        if isinstance(txt_data, dict):
            answers = txt_data.get("Answer") or []
            for rec in answers[:8]:
                if not isinstance(rec, dict):
                    continue
                data = rec.get("data") or ""

                # Google Site Verify
                if data.startswith('"google-site-verification=') or "google-site-verification=" in data:
                    findings.append(Finding(
                        kind="signal", source="domain_deep_intel",
                        title="Google Site Verification: " + domain,
                        url="https://" + domain,
                        snippet="DNS TXT: google-site-verification=" + data[:60],
                        evidence="dns_check", tier=1,
                        data={"class": "news", "value": "google_site_verify"},
                    ))

                # Microsoft / Office 365 verification
                if "MS=" in data or "ms=" in data.lower():
                    ms_m = re.search(r'[Mm][Ss]=([A-Za-z0-9]+)', data)
                    if ms_m:
                        findings.append(Finding(
                            kind="signal", source="domain_deep_intel",
                            title="Microsoft 365 verified: " + domain,
                            url="https://" + domain,
                            snippet="DNS TXT: MS=" + ms_m.group(1) + " (Office 365 tenant)",
                            evidence="dns_check", tier=1,
                            data={"class": "news", "value": "microsoft_365_verify",
                                  "ms_token": ms_m.group(1)},
                        ))

                # Atlassian verification
                if "atlassian-domain-verification=" in data.lower():
                    findings.append(Finding(
                        kind="signal", source="domain_deep_intel",
                        title="Atlassian (Jira/Confluence) verified: " + domain,
                        url="https://" + domain,
                        snippet="DNS TXT: atlassian-domain-verification",
                        evidence="dns_check", tier=2,
                        data={"class": "news", "value": "atlassian_verify"},
                    ))

                # Stripe, Twilio, SendGrid verification
                for svc_name in ["stripe-verification=", "twilio-domain-verify=", "sendgrid-domain-"]:
                    if svc_name in data.lower():
                        findings.append(Finding(
                            kind="signal", source="domain_deep_intel",
                            title=svc_name.split("=")[0].title() + " service: " + domain,
                            url="https://" + domain,
                            snippet="DNS TXT: " + svc_name + " present",
                            evidence="dns_check", tier=2,
                            data={"class": "news", "value": svc_name.split("=")[0]},
                        ))
    except Exception:
        pass

    # 2. MX records (email provider)
    try:
        mx_data = await client.get_json(
            "https://dns.google/resolve?name=" + domain + "&type=MX",
        )
        if isinstance(mx_data, dict):
            answers = mx_data.get("Answer") or []
            mx_hosts = []
            for rec in answers[:4]:
                if isinstance(rec, dict):
                    data = rec.get("data") or ""
                    # MX record: "10 mail.example.com."
                    parts = data.split(" ", 1)
                    if len(parts) == 2:
                        mx_hosts.append(parts[1].rstrip("."))

            if mx_hosts:
                # Identify email provider
                provider = ""
                mx_str = " ".join(mx_hosts).lower()
                if "google" in mx_str or "gmail" in mx_str or "aspmx" in mx_str:
                    provider = "Google Workspace"
                elif "outlook" in mx_str or "microsoft" in mx_str or "protection.outlook" in mx_str:
                    provider = "Microsoft 365"
                elif "zoho" in mx_str:
                    provider = "Zoho Mail"
                elif "protonmail" in mx_str:
                    provider = "ProtonMail"
                elif "fastmail" in mx_str:
                    provider = "Fastmail"
                elif "mxroute" in mx_str:
                    provider = "MXRoute"

                findings.append(Finding(
                    kind="signal", source="domain_deep_intel",
                    title="Email provider: " + (provider or mx_hosts[0]) + " for " + domain,
                    url="https://" + domain,
                    snippet="MX records: " + ", ".join(mx_hosts[:3])
                            + (" (provider=" + provider + ")" if provider else ""),
                    evidence="dns_check", tier=2,
                    data={"class": "news", "value": "mx=" + (provider or mx_hosts[0])},
                ))
    except Exception:
        pass

    # 3. URLVoid scan (IP + ASN + blacklist status)
    try:
        urlvoid_resp = await client.get(
            "https://www.urlvoid.com/scan/" + domain + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if urlvoid_resp.status_code == 200:
            html = urlvoid_resp.text
            # Extract IP address
            ip_m = re.search(r'IP Address</td>\s*<td[^>]*>\s*<a[^>]*>([0-9.]+)</a>', html, re.IGNORECASE)
            asn_m = re.search(r'ASN</td>\s*<td[^>]*>\s*([^\s<]+)', html, re.IGNORECASE)
            country_m = re.search(r'Country</td>\s*<td[^>]*>\s*<[^>]+>([^<]+)<', html, re.IGNORECASE)
            isp_m = re.search(r'ISP</td>\s*<td[^>]*>\s*([^<]+)<', html, re.IGNORECASE)

            ip_addr = ip_m.group(1) if ip_m else ""
            asn = asn_m.group(1).strip() if asn_m else ""
            country = country_m.group(1).strip() if country_m else ""
            isp = isp_m.group(1).strip() if isp_m else ""

            if ip_addr:
                findings.append(Finding(
                    kind="signal", source="domain_deep_intel",
                    title="Domain IP: " + domain + " → " + ip_addr
                          + (" [" + country + "]" if country else ""),
                    url="https://www.urlvoid.com/scan/" + domain + "/",
                    snippet="URLVoid: domain=" + domain + " ip=" + ip_addr
                            + (" asn=" + asn if asn else "")
                            + (" isp=" + isp[:30] if isp else "")
                            + (" country=" + country if country else ""),
                    evidence="page_check", tier=2,
                    data={"class": "ip", "value": ip_addr,
                          "asn": asn, "country": country},
                    emit_lead={"kind": "ip", "value": ip_addr} if ip_addr else None,
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_deep_intel: no deep data for " + domain)
    return ModuleResult(findings=findings)
