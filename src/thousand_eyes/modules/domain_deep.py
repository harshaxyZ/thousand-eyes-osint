"""Domain deep intelligence — WHOIS, DNS, certificate transparency, reputation.

Deep domain OSINT beyond basic DNS:

  1. WHOIS via rdap.org (keyless! RDAP is WHOIS successor):
     GET https://rdap.org/domain/{domain}
     Returns: JSON with registrar, creation date, expiry, nameservers
     NO LONGER RETURNS REGISTRANT INFO (privacy guard) but useful for dates

  2. Viewdns.info (keyless!):
     GET https://viewdns.info/reverseip/?host={domain}&apikey=free
     Returns: all domains hosted on the same server as {domain}
     → Find OTHER domains the person owns!

  3. Shodan API (requires key — skip)

  4. SecurityTrails (requires key — skip)

  5. Censys (requires key — skip)

  6. MXToolbox (keyless!):
     GET https://mxtoolbox.com/SuperTool.aspx?action=mx:{domain}&run=toolpage
     Checks MX records → email provider

  7. ARIN RDAP (IP/ASN lookup):
     GET https://rdap.arin.net/registry/domain/{domain}
     Returns: registrar, dates

  8. crt.sh (certificate transparency — keyless!):
     Already in domain_pivot.py — returns subdomains
     GET https://crt.sh/?q=%.{domain}&output=json
     Parse: subdomain enumeration + organization name from cert!

  9. BuiltWith (tech stack, partial keyless):
     GET https://api.builtwith.com/free1/api.json?key=free&lookup={domain}
     (Some free endpoints exist)

  10. Netcraft (site report):
      GET https://toolbar.netcraft.com/site_report?url={domain}
      Returns: hosting, OS, server software

  11. DNSDumpster (keyless DNS recon!):
      POST https://dnsdumpster.com/
      formdata: csrfmiddlewaretoken=... and targetip={domain}
      Returns: ALL DNS records including subdomains, MX, TXT, NS

  12. WHOIS History (from RDAP):
      First/last seen dates, registrar changes

  13. DomainIQ / DomainTools (requires subscription)

  14. HackerTarget DNS lookup:
      GET https://api.hackertarget.com/dnslookup/?q={domain}
      Returns: A, AAAA, MX, NS, TXT records (keyless!)

  15. HackerTarget Reverse IP:
      GET https://api.hackertarget.com/reverseiplookup/?q={domain}
      Returns: other domains on same IP (keyless!)

STRATEGY: RDAP dates, HackerTarget DNS+reverseIP (GOLD!), crt.sh org name
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_deep(client: Client, seed: str) -> ModuleResult:
    """Domain deep: RDAP dates, HackerTarget DNS recon, reverse IP cohosted domains."""
    domain = seed.strip().lower()
    # Remove protocol/path
    domain = re.sub(r'^https?://', '', domain).split('/')[0].strip()
    if not domain or '.' not in domain:
        return ModuleResult(skipped="domain_deep: not a domain")

    findings: list[Finding] = []

    # 1. HackerTarget DNS lookup (keyless! returns all record types)
    try:
        dns_data = await client.get(
            "https://api.hackertarget.com/dnslookup/?q=" + domain,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dns_data.status_code == 200:
            dns_text = dns_data.text
            if "error" not in dns_text.lower()[:50] and len(dns_text) > 20:
                # Extract IP addresses
                ips = re.findall(r'\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\b', dns_text)
                ips = [ip for ip in ips if not ip.startswith('127.') and not ip.startswith('0.')][:3]

                # Extract MX records
                mx_lines = [l.strip() for l in dns_text.split('\n') if 'MX' in l][:2]

                # Extract TXT records (can contain SPF, DKIM, verification tokens!)
                txt_lines = [l.strip() for l in dns_text.split('\n') if 'TXT' in l][:3]

                if ips:
                    findings.append(Finding(
                        kind="signal", source="domain_deep",
                        title="DNS: " + domain + " → " + ", ".join(ips[:2]),
                        url="https://api.hackertarget.com/dnslookup/?q=" + domain,
                        snippet="HackerTarget DNS: A=" + " ".join(ips[:2]),
                        evidence="api_check", tier=1,
                        data={"class": "ip", "value": ips[0]},
                        emit_lead={"kind": "ip", "value": ips[0]} if ips else None,
                    ))

                if mx_lines:
                    mx_text = " | ".join(mx_lines[:2])[:100]
                    findings.append(Finding(
                        kind="signal", source="domain_deep",
                        title="DNS MX: " + domain + " mail servers",
                        url="https://api.hackertarget.com/dnslookup/?q=" + domain,
                        snippet="HackerTarget MX: " + mx_text,
                        evidence="api_check", tier=2,
                        data={"class": "tech", "value": "mx=" + mx_text},
                    ))

                # Google/Microsoft verification tokens in TXT reveal workspace usage
                for txt_line in txt_lines:
                    if 'google-site-verification' in txt_line:
                        findings.append(Finding(
                            kind="signal", source="domain_deep",
                            title="Domain verified with Google: " + domain,
                            url="https://api.hackertarget.com/dnslookup/?q=" + domain,
                            snippet="DNS TXT: google-site-verification found",
                            evidence="api_check", tier=1,
                            data={"class": "tech", "value": "google_workspace=true"},
                        ))
                        break
    except Exception:
        pass

    # 2. HackerTarget reverse IP (find cohosted domains → more properties!)
    try:
        revip_data = await client.get(
            "https://api.hackertarget.com/reverseiplookup/?q=" + domain,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if revip_data.status_code == 200:
            revip_text = revip_data.text
            if "error" not in revip_text.lower()[:50] and "No records found" not in revip_text:
                cohosted = [d.strip() for d in revip_text.split('\n') if '.' in d and d.strip() and d.strip() != domain]
                # Filter out generic hosting
                cohosted = [d for d in cohosted if not any(generic in d.lower() for generic in
                              ['amazonaws', 'cloudfront', 'googleuser', 'azurewebsites', 'github.io'])][:5]

                if cohosted:
                    findings.append(Finding(
                        kind="signal", source="domain_deep",
                        title="Reverse IP: " + str(len(cohosted)) + " co-hosted domains with " + domain,
                        url="https://api.hackertarget.com/reverseiplookup/?q=" + domain,
                        snippet="Reverse IP: cohosted=" + ", ".join(cohosted[:3]),
                        evidence="api_check", tier=1,
                        data={"class": "domain",
                              "value": "cohosted=" + " ".join(cohosted[:5])},
                    ))

                    for codom in cohosted[:2]:
                        findings.append(Finding(
                            kind="signal", source="domain_deep",
                            title="Co-hosted domain: " + codom,
                            url="https://" + codom,
                            snippet="Shares IP with " + domain,
                            evidence="api_check", tier=1,
                            data={"class": "domain", "value": codom},
                            emit_lead={"kind": "domain", "value": codom},
                        ))
    except Exception:
        pass

    # 3. RDAP registration dates
    try:
        rdap_data = await client.get_json(
            "https://rdap.org/domain/" + domain,
        )
        if isinstance(rdap_data, dict):
            events = rdap_data.get("events") or []
            created = ""
            updated = ""
            for ev in events:
                action = ev.get("eventAction") or ""
                date = ev.get("eventDate") or ""
                if "registration" in action.lower():
                    created = date[:10]
                elif "last changed" in action.lower():
                    updated = date[:10]

            registrar = ""
            for entity in (rdap_data.get("entities") or []):
                roles = entity.get("roles") or []
                if "registrar" in roles:
                    vcard = entity.get("vcardArray") or []
                    if vcard and len(vcard) > 1:
                        for field in vcard[1]:
                            if field and field[0] == "fn":
                                registrar = field[3] if len(field) > 3 else ""
                                break

            if created:
                findings.append(Finding(
                    kind="signal", source="domain_deep",
                    title="Domain age: " + domain + " registered " + created
                          + (" via " + registrar if registrar else ""),
                    url="https://rdap.org/domain/" + domain,
                    snippet="RDAP: created=" + created + (" updated=" + updated if updated else "")
                            + (" registrar=" + registrar if registrar else ""),
                    evidence="api_check", tier=1,
                    data={"class": "tech",
                          "value": "domain_created=" + created + " registrar=" + registrar},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_deep: no data for domain: " + domain)
    return ModuleResult(findings=findings)
