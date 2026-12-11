"""DNS pivot intelligence â€” from domain to IP to org to related domains.

DNS is the BEST pivot source for domain-based OSINT:

  1. Passive DNS via SecurityTrails-like sources:
     - HackerTarget DNS lookup (keyless!):
       GET https://api.hackertarget.com/dnslookup/?q={domain}
       Returns: A, MX, NS, TXT records

  2. ViewDNS reverse IP lookup:
     GET https://api.viewdns.info/reverseip/?host={domain}&apikey=demo&output=json
     (Demo key works for a few lookups)
     Returns: other domains on same IP (shared hosting!)

  3. DNS TXT record analysis:
     TXT records are GOLD:
     - v=spf1: mail servers, authorized senders
     - google-site-verification=: Google property verification
     - facebook-domain-verification=: Facebook page owner
     - apple-developer-verification=: Apple developer
     - ms-asv=: Microsoft ASV verification
     - stripe-verification=: Stripe merchant
     - keybase-site-verification=: Keybase identity proof!
     - have-i-been-pwned-verification=: HIBP verification
     - _atproto=did=...: Bluesky custom domain DID!
     - v=DMARC1: DMARC policy (p=reject/quarantine/none)
     - v=DKIM1: DKIM public key

  4. DNS NS records:
     NS servers reveal hosting provider!
     - cloudflare.com â†’ Cloudflare
     - awsdns â†’ AWS Route53
     - azure-dns.com â†’ Azure
     - domaincontrol.com â†’ GoDaddy
     - registrar-servers.com â†’ Namecheap
     - nsone.net â†’ NSONE/IBM
     - ns.hetzner.com â†’ Hetzner
     - name.com â†’ Name.com

  5. DNS MX records:
     MX = email provider!
     - google.com MX â†’ Google Workspace / Gmail
     - protection.outlook.com â†’ Microsoft 365
     - mxroute.com â†’ MXRoute
     - privateemail.com â†’ Namecheap email
     - mx.zoho.com â†’ Zoho Mail
     - aspmx.l.google.com â†’ Google

  6. AXFR / Zone transfer:
     If DNS server allows AXFR, we get ALL records!
     Modern servers block this, but worth trying
     Via HackerTarget: GET https://api.hackertarget.com/zonetransfer/?q={domain}

  7. Certificate Transparency via HackerTarget:
     GET https://api.hackertarget.com/subnetcalc/?q={domain}

  8. IP-to-ASN:
     GET https://api.hackertarget.com/aslookup/?q={ip}
     Returns: AS number, org name

  9. WHOIS via HackerTarget (free):
     GET https://api.hackertarget.com/whois/?q={domain}
     Returns: registrar, dates, nameservers

  10. Shared hosting detection:
      If many domains share the same IP, it's shared hosting
      vs. dedicated server = more valuable target
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


NAMESERVER_PROVIDERS = {
    "cloudflare": "Cloudflare",
    "awsdns": "AWS Route53",
    "azure-dns": "Azure DNS",
    "domaincontrol": "GoDaddy",
    "registrar-servers": "Namecheap",
    "nsone.net": "NSONE/IBM",
    "hetzner": "Hetzner",
    "dnsimple": "DNSimple",
    "pair.com": "Pair Networks",
}

MX_PROVIDERS = {
    "google.com": "Google Workspace",
    "aspmx.l.google": "Gmail/Google",
    "protection.outlook.com": "Microsoft 365",
    "zoho.com": "Zoho Mail",
    "mxroute.com": "MXRoute",
    "privateemail.com": "Namecheap Email",
    "mailgun.org": "Mailgun",
    "sendgrid.net": "SendGrid",
    "amazonses.com": "Amazon SES",
    "protonmail": "Proton Mail",
    "fastmail": "Fastmail",
}

TXT_VERIFICATIONS = {
    "google-site-verification": "Google Search Console",
    "facebook-domain-verification": "Facebook Business",
    "apple-developer-verification": "Apple Developer",
    "ms-asv": "Microsoft",
    "stripe-verification": "Stripe merchant",
    "keybase-site-verification": "Keybase identity",
    "have-i-been-pwned-verification": "HIBP",
    "_atproto": "Bluesky (ATProto)",
    "shopify-verification": "Shopify store",
    "pinterest-site-verification": "Pinterest",
    "zoom-domain-verification": "Zoom",
    "docusign": "DocuSign",
    "atlassian-domain-verification": "Atlassian (Jira/Confluence)",
    "adobe-idp-site-verification": "Adobe",
}


async def dns_pivot(client: Client, seed: str) -> ModuleResult:
    """DNS pivot: TXT verification tokens, MX provider, NS host, shared IP reverse."""
    domain = seed.strip().lower().lstrip("https://").lstrip("http://").split("/")[0]
    if not domain or "." not in domain:
        return ModuleResult(skipped="dns_pivot: invalid domain")

    findings: list[Finding] = []

    # 1. Full DNS lookup via HackerTarget
    try:
        dns_resp = await client.get(
            "https://api.hackertarget.com/dnslookup/",
            params={"q": domain},
        )
        if dns_resp.status_code == 200 and dns_resp.text:
            lines = dns_resp.text.strip().split("\n")

            mx_records = []
            txt_records = []
            ns_records = []
            a_records = []

            for line in lines:
                line = line.strip()
                if " IN MX " in line or " MX " in line:
                    mx_records.append(line)
                elif " IN TXT " in line or " TXT " in line:
                    txt_records.append(line)
                elif " IN NS " in line or " NS " in line:
                    ns_records.append(line)
                elif " IN A " in line or (" A " in line and re.search(r'\d+\.\d+\.\d+\.\d+', line)):
                    a_records.append(line)

            # Analyze MX records
            if mx_records:
                mx_text = " ".join(mx_records).lower()
                for key, provider in MX_PROVIDERS.items():
                    if key in mx_text:
                        findings.append(Finding(
                            kind="signal", source="dns_pivot",
                            title="Email provider: " + provider + " for " + domain,
                            url="https://" + domain,
                            snippet="MX record: " + mx_records[0][:60],
                            evidence="api_check", tier=1,
                            data={"class": "infrastructure", "value": "email_provider=" + provider},
                        ))
                        break

            # Analyze NS records
            if ns_records:
                ns_text = " ".join(ns_records).lower()
                for key, provider in NAMESERVER_PROVIDERS.items():
                    if key in ns_text:
                        findings.append(Finding(
                            kind="signal", source="dns_pivot",
                            title="DNS host: " + provider + " for " + domain,
                            url="https://" + domain,
                            snippet="NS record: " + ns_records[0][:60],
                            evidence="api_check", tier=1,
                            data={"class": "infrastructure", "value": "dns_provider=" + provider},
                        ))
                        break

            # Analyze TXT records for verification tokens
            for txt_line in txt_records:
                txt_low = txt_line.lower()
                for key, service in TXT_VERIFICATIONS.items():
                    if key.lower() in txt_low:
                        # Extract the verification token
                        token_m = re.search(r'=([A-Za-z0-9_-]{10,60})', txt_line)
                        token = token_m.group(1) if token_m else ""

                        findings.append(Finding(
                            kind="signal", source="dns_pivot",
                            title="Domain verified with: " + service + " â†’ " + domain,
                            url="https://" + domain,
                            snippet="TXT: " + key + "=" + token[:40] + " â†’ " + service,
                            evidence="api_check", tier=1,
                            data={"class": "identity",
                                  "value": "verified_with=" + service},
                        ))

                        # ATProto DID â†’ Bluesky handle!
                        if key == "_atproto" and "did=" in txt_low:
                            did_m = re.search(r'did=(did:[a-z]+:[A-Za-z0-9._:]+)', txt_line, re.I)
                            if did_m:
                                did = did_m.group(1)
                                findings.append(Finding(
                                    kind="identity", source="dns_pivot",
                                    title="Bluesky DID: " + did + " â†’ custom domain: " + domain,
                                    url="https://bsky.app/profile/" + domain,
                                    snippet="ATProto: " + domain + " â†’ " + did,
                                    evidence="api_check", tier=1,
                                    data={"class": "account", "platform": "bluesky",
                                          "value": domain},
                                ))
                        break

            # Extract A record IP
            if a_records:
                ip_m = re.search(r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', a_records[0])
                if ip_m:
                    ip = ip_m.group(1)
                    findings.append(Finding(
                        kind="signal", source="dns_pivot",
                        title="Domain resolves to: " + ip,
                        url="https://ipinfo.io/" + ip,
                        snippet=domain + " A record: " + ip,
                        evidence="api_check", tier=2,
                        data={"class": "ip", "value": ip},
                        emit_lead={"kind": "ip", "value": ip},
                    ))
    except Exception:
        pass

    # 2. Zone transfer attempt (usually fails but free data if not)
    try:
        zt_resp = await client.get(
            "https://api.hackertarget.com/zonetransfer/",
            params={"q": domain},
        )
        if zt_resp.status_code == 200 and zt_resp.text and "error" not in zt_resp.text.lower()[:20]:
            lines = [l.strip() for l in zt_resp.text.split("\n") if l.strip()]
            if len(lines) > 3:
                findings.append(Finding(
                    kind="signal", source="dns_pivot",
                    title="Zone transfer succeeded: " + str(len(lines)) + " records for " + domain,
                    url="https://api.hackertarget.com/zonetransfer/?q=" + domain,
                    snippet="Zone transfer: " + lines[0][:40] + " ... +" + str(len(lines)) + " records",
                    evidence="api_check", tier=1,
                    data={"class": "infrastructure",
                          "value": "zone_transfer_success=true"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dns_pivot: no DNS intelligence for: " + domain)
    return ModuleResult(findings=findings)
