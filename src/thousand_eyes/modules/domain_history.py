"""Domain history intelligence — WHOIS history, DNS history, registrar pivots.

Historical domain data reveals:

  1. WHOIS history via DomainTools-like sources:
     Historical registrant data (pre-GDPR often public)
     - registrant name
     - registrant email
     - registrant org
     - registrant phone

  2. DomainIQ (some free data):
     GET https://www.domainiq.com/domain-reports?domain={domain}
     Partial data without account

  3. ViewDNS WHOIS history:
     GET https://viewdns.info/whoishistory/?domain={domain}
     Shows historical WHOIS records with dates!
     Completely keyless!

  4. DomainHistory.com:
     GET https://www.domainhistory.net/pages/en/search.php?domain={domain}
     Historical data since domain was first registered

  5. Wayback Machine domain history:
     GET http://web.archive.org/web/*/{domain}
     First crawl date = domain first seen date
     CDX API: GET https://web.archive.org/cdx/search/cdx?url={domain}

  6. DomainCrawler (commercial, some free):
     Skip

  7. ICANN WHOIS:
     GET https://lookup.icann.org/api/lookup?name={domain}&type=domain
     Returns: registrar, creation date, expiry, registrar country

  8. DomainBigData:
     GET https://domainbigdata.com/{domain}
     Shows: registrant email (if historically public), hosting history

  9. HackerTarget WHOIS (keyless):
     GET https://api.hackertarget.com/whois/?q={domain}
     Returns full WHOIS text including registrant info

  10. Registrar-specific lookups:
      - GoDaddy: https://who.is/whois/{domain}
      - Namecheap: https://www.namecheap.com/domains/whois/result?domain={domain}

  11. RDAP (modern WHOIS replacement):
      GET https://rdap.org/domain/{domain}
      Returns JSON WHOIS with structured registrant data!
      (This is in domain_registration arm but we can extend)

  12. DNS History via SecurityTrails-like:
      GET https://api.hackertarget.com/dnslookup/?q={domain}
      Current DNS
      For historical: GET https://securitytrails.com/domain/{domain}/history (requires account)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def domain_history(client: Client, seed: str) -> ModuleResult:
    """Domain history: HackerTarget WHOIS, Wayback first crawl, ViewDNS history."""
    domain = seed.strip().lower().lstrip("https://").lstrip("http://").split("/")[0]
    if not domain or "." not in domain:
        return ModuleResult(skipped="domain_history: invalid domain")

    findings: list[Finding] = []

    # 1. HackerTarget WHOIS (keyless, full WHOIS text)
    try:
        whois_resp = await client.get(
            "https://api.hackertarget.com/whois/",
            params={"q": domain},
        )
        if whois_resp.status_code == 200 and whois_resp.text:
            whois_text = whois_resp.text

            # Extract key WHOIS fields
            created_m = re.search(r'(?:Creation Date|Created On|Registered):\s*([^\n]{6,30})', whois_text, re.I)
            updated_m = re.search(r'(?:Updated Date|Last Modified|Updated):\s*([^\n]{6,30})', whois_text, re.I)
            expires_m = re.search(r'(?:Expiry Date|Expiration Date|Expires):\s*([^\n]{6,30})', whois_text, re.I)
            registrar_m = re.search(r'Registrar:\s*([^\n]{3,60})', whois_text, re.I)
            nameserver_m = re.search(r'Name Server:\s*([^\n]{3,60})', whois_text, re.I)

            # Registrant details (pre-GDPR often present)
            reg_name_m = re.search(r'Registrant Name:\s*([^\n]{3,60})', whois_text, re.I)
            reg_email_m = re.search(r'Registrant Email:\s*([^\n@]+@[^\n]{3,50})', whois_text, re.I)
            reg_org_m = re.search(r'Registrant Org(?:anization)?:\s*([^\n]{3,60})', whois_text, re.I)
            reg_country_m = re.search(r'Registrant Country:\s*([^\n]{2,30})', whois_text, re.I)

            created = created_m.group(1).strip()[:20] if created_m else ""
            registrar = registrar_m.group(1).strip()[:40] if registrar_m else ""
            reg_name = reg_name_m.group(1).strip() if reg_name_m else ""
            reg_email = reg_email_m.group(1).strip() if reg_email_m else ""
            reg_org = reg_org_m.group(1).strip() if reg_org_m else ""
            reg_country = reg_country_m.group(1).strip()[:30] if reg_country_m else ""

            if created or registrar:
                findings.append(Finding(
                    kind="signal", source="domain_history",
                    title="WHOIS: " + domain + " registered "
                          + created[:10] + (" via " + registrar if registrar else ""),
                    url="https://who.is/whois/" + domain,
                    snippet="WHOIS: created=" + created + " registrar=" + registrar,
                    evidence="api_check", tier=1,
                    data={"class": "infrastructure",
                          "value": "registered=" + created[:10]},
                ))

            if reg_name and "redacted" not in reg_name.lower() and "privacy" not in reg_name.lower():
                findings.append(Finding(
                    kind="identity", source="domain_history",
                    title="WHOIS registrant: " + reg_name
                          + (" | " + reg_country if reg_country else ""),
                    url="https://who.is/whois/" + domain,
                    snippet="WHOIS: registrant=" + reg_name + " org=" + reg_org + " country=" + reg_country,
                    evidence="api_check", tier=1,
                    data={"class": "name", "value": reg_name},
                ))

            if reg_email and "@" in reg_email and "redacted" not in reg_email.lower():
                findings.append(Finding(
                    kind="identity", source="domain_history",
                    title="WHOIS registrant email: " + reg_email,
                    url="https://who.is/whois/" + domain,
                    snippet="WHOIS: registrant_email=" + reg_email,
                    evidence="api_check", tier=1,
                    data={"class": "email", "value": reg_email.lower()},
                    emit_lead={"kind": "email", "value": reg_email.lower()},
                ))
    except Exception:
        pass

    # 2. Wayback Machine first crawl date
    try:
        cdx_data = await client.get_json(
            "http://web.archive.org/cdx/search/cdx",
            params={
                "url": domain,
                "output": "json",
                "limit": "1",
                "fl": "timestamp",
                "filter": "statuscode:200",
                "from": "19960101",
            },
        )
        if isinstance(cdx_data, list) and len(cdx_data) >= 2:
            first_ts = str(cdx_data[1][0]) if cdx_data[1] else ""
            if first_ts and len(first_ts) >= 8:
                first_date = first_ts[:4] + "-" + first_ts[4:6] + "-" + first_ts[6:8]
                findings.append(Finding(
                    kind="signal", source="domain_history",
                    title="Wayback: " + domain + " first crawled " + first_date,
                    url="https://web.archive.org/web/" + first_ts + "*/" + domain,
                    snippet="Wayback Machine: " + domain + " first indexed " + first_date,
                    evidence="api_check", tier=2,
                    data={"class": "timeline", "value": "first_seen=" + first_date},
                ))
    except Exception:
        pass

    # 3. ICANN WHOIS API
    try:
        icann_data = await client.get_json(
            "https://lookup.icann.org/api/lookup",
            params={"name": domain, "type": "domain"},
        )
        if isinstance(icann_data, dict):
            rdap = icann_data.get("rdap") or icann_data
            status = rdap.get("status") or []
            events = rdap.get("events") or []

            for event in events:
                if isinstance(event, dict) and "registration" in str(event.get("eventAction") or "").lower():
                    reg_date = str(event.get("eventDate") or "")[:10]
                    if reg_date:
                        findings.append(Finding(
                            kind="signal", source="domain_history",
                            title="ICANN RDAP: " + domain + " registered " + reg_date,
                            url="https://lookup.icann.org/en/lookup?name=" + domain,
                            snippet="ICANN RDAP: registration date=" + reg_date,
                            evidence="api_check", tier=2,
                            data={"class": "infrastructure",
                                  "value": "icann_registered=" + reg_date},
                        ))
                    break
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="domain_history: no history data for: " + domain)
    return ModuleResult(findings=findings)
