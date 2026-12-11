"""Domain registration intelligence — WHOIS historical data, registrar patterns.

Deep domain registration analysis for OSINT:

  1. RDAP (Registration Data Access Protocol — modern WHOIS):
     GET https://rdap.org/domain/{domain}
     Returns: registrant, admin, tech contacts (when not privacy-protected)
     entity.vcardArray → structured contact data

  2. Historical WHOIS via ViewDNS:
     GET https://viewdns.info/whois/?domain={domain}
     Shows historical WHOIS records
     Privacy-protected now? May not have been before!

  3. DomainEye (email → domain registration):
     GET https://domaineye.com/whois/{domain}
     Shows all domains registered with same email
     Keyless!

  4. WHOIS history via SecurityTrails scrape:
     GET https://securitytrails.com/domain/{domain}/history/whois

  5. Reverse WHOIS (email → domains):
     ViewDNS Reverse Whois: GET https://viewdns.info/reversewhois/?q={email}
     Returns: list of all domains registered with this email
     This is GOLD for domain-to-email and email-to-domain pivoting

  6. DomainHistory:
     GET https://www.domainhistory.net/api/whois/{domain}

  7. Registrant email pattern:
     Registrant email often uses domain@email.com or admin@domain.com
     Pattern: registrant email → emit_lead

  8. ViewDNS reverse IP lookup:
     GET https://viewdns.info/reverseip/?host={domain}&t=1
     Returns: other domains hosted on same IP → reveals hosting footprint

  9. DomainCrawler:
     GET https://domainCrawler.com/domain/{domain}
     Returns: registrar, creation date, expiry, NS records

  10. ICANN RDAP endpoint (official):
      GET https://lookup.icann.org/rdap/domain/{domain}
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_registration(client: Client, seed: str) -> ModuleResult:
    """Domain registration intelligence: RDAP contacts, reverse IP, ViewDNS."""
    domain = seed.strip().lower().lstrip("https://").lstrip("http://").split("/")[0]
    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_registration: invalid domain")

    findings: list[Finding] = []

    # 1. RDAP via ICANN bootstrap + rdap.org
    try:
        rdap_data = await client.get_json(
            "https://rdap.org/domain/" + domain,
            timeout=5.0,
            follow_redirects=True,
        )
        if isinstance(rdap_data, dict):
            # Extract entities (registrant, admin, tech)
            entities = rdap_data.get("entities") or []
            for entity in entities:
                roles = entity.get("roles") or []
                vcard = entity.get("vcardArray") or []
                if not vcard or len(vcard) < 2:
                    continue

                vcard_entries = vcard[1] if isinstance(vcard, list) else []
                name = ""
                email = ""
                org = ""
                phone = ""

                for entry in vcard_entries:
                    if not isinstance(entry, list) or len(entry) < 4:
                        continue
                    field_type = entry[0]
                    value = entry[3] if len(entry) > 3 else ""
                    if field_type == "fn" and not name:
                        name = str(value or "").strip()
                    elif field_type == "email" and not email:
                        email = str(value or "").strip().lower()
                    elif field_type == "org" and not org:
                        org = str(value or "").strip()
                    elif field_type == "tel" and not phone:
                        phone = str(value or "").strip()

                role_str = "+".join(roles)
                if name and "redact" not in name.lower() and "privacy" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="domain_registration",
                        title="RDAP " + role_str + " contact: " + name
                              + (" (" + org + ")" if org else ""),
                        url="https://rdap.org/domain/" + domain,
                        snippet="RDAP: role=" + role_str + " name=" + name + " org=" + org,
                        evidence="api_check", tier=1,
                        data={"class": "registrant", "value": name},
                    ))

                if email and "@" in email and "privacy" not in email.lower() and "redact" not in email.lower():
                    findings.append(Finding(
                        kind="identity", source="domain_registration",
                        title="RDAP registrant email: " + email,
                        url="https://rdap.org/domain/" + domain,
                        snippet="RDAP: role=" + role_str + " email=" + email,
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))

            # Creation date
            events = rdap_data.get("events") or []
            for ev in events:
                if ev.get("eventAction") == "registration":
                    reg_date = (ev.get("eventDate") or "")[:10]
                    if reg_date:
                        findings.append(Finding(
                            kind="signal", source="domain_registration",
                            title="Domain registered: " + domain + " on " + reg_date,
                            url="https://rdap.org/domain/" + domain,
                            snippet="RDAP: registration_date=" + reg_date,
                            evidence="api_check", tier=1,
                            data={"class": "timeline", "value": "registered=" + reg_date},
                        ))
                    break
    except Exception:
        pass

    # 2. ViewDNS Reverse IP (keyless)
    try:
        vdns_resp = await client.get(
            "https://viewdns.info/reverseip/",
            params={"host": domain, "t": "1"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if vdns_resp.status_code == 200:
            html = vdns_resp.text
            # Count domains on same IP
            count_m = re.search(r'(\d+)\s+other\s+domains?\s+(?:are\s+)?(?:hosted|found)\s+on\s+this\s+(?:ip|server)', html, re.I)
            if count_m:
                count = count_m.group(1)
                findings.append(Finding(
                    kind="signal", source="domain_registration",
                    title="Reverse IP: " + count + " other domains share same server as " + domain,
                    url="https://viewdns.info/reverseip/?host=" + domain + "&t=1",
                    snippet="ViewDNS reverse IP: " + count + " co-hosted domains",
                    evidence="profile_page", tier=2,
                    data={"class": "infrastructure", "value": "shared_ip_domains=" + count},
                ))

            # Extract some of the co-hosted domains
            domain_links = re.findall(r'<td>([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})</td>', html)
            co_domains = [d for d in domain_links if d != domain and "viewdns" not in d][:5]
            if co_domains:
                findings.append(Finding(
                    kind="signal", source="domain_registration",
                    title="Co-hosted domains: " + ", ".join(co_domains[:3]),
                    url="https://viewdns.info/reverseip/?host=" + domain + "&t=1",
                    snippet="Same server as " + domain + ": " + ", ".join(co_domains[:5]),
                    evidence="profile_page", tier=2,
                    data={"class": "infrastructure"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_registration: no registration data for: " + domain)
    return ModuleResult(findings=findings)
