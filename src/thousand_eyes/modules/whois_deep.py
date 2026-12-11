"""WHOIS deep — registrant email, name, phone from multiple WHOIS providers.

WHOIS data is the richest public identity source for domain owners:
  Registrant Name: John Doe
  Registrant Email: john@domain.com (or privacy proxy)
  Registrant Phone: +1.2125551234
  Registrant Organization: Doe Consulting
  Registrant Address: 123 Main St, New York, NY 10001

Privacy proxy detection: GoDaddy Privacy, WhoisGuard, etc.
But: many small business owners and developers still use real data.
Historical WHOIS shows BEFORE they enabled privacy protection.

Sources:
  1. RDAP IANA (official, structured JSON):
     https://rdap.iana.org/domain/{tld} → redirect to registrar RDAP
     https://rdap.verisign.com/com/v1/domain/{domain}
     Programmatic: https://rdap.org/domain/{domain}
  2. WHOIS XML API (keyless community endpoint):
     https://www.whoisxmlapi.com (requires key)
     Alternative: jsonwhois.com, whoisjson.com
  3. HackerTarget WHOIS (keyless!):
     https://api.hackertarget.com/whois/?q={domain}
     Returns raw WHOIS text
  4. DomainBigData (historical WHOIS):
     https://domainbigdata.com/{domain} → scrape for history
  5. ViewDNS.info WHOIS history:
     https://viewdns.info/whoishistory/?domain={domain}
  6. SpyOnWeb: IP cross-reference → domains on same server
     https://api.spyonweb.com/v1/domain/{domain} (keyless basic)
  7. BGP.tools ASN/IP info:
     https://bgp.tools/prefix/{ip} or /asn/{asn}
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


_EMAIL_RE = re.compile(
    r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}')
_PHONE_RE = re.compile(
    r'(?:Tel(?:ephone)?|Phone|Fax|Phone Number)\s*[\.:]+\s*([+\d][\d.\s()-]{6,20})',
    re.I)
_PRIVACY_KEYWORDS = {
    "privacyguard", "whoisguard", "domainsbyproxy", "privacy",
    "redacted", "gdpr", "masked", "identity protect", "withheld",
    "registrant redacted", "contactprivacy", "data protected"
}


def _is_privacy_proxy(text: str) -> bool:
    low = text.lower()
    return any(kw in low for kw in _PRIVACY_KEYWORDS)


async def whois_deep(client: Client, seed: str) -> ModuleResult:
    """Deep WHOIS intelligence: registrant identity from multiple WHOIS sources."""
    domain = seed.strip().lstrip("@").lower()
    if not domain or "." not in domain:
        return ModuleResult(skipped="whois_deep: not a domain")

    findings: list[Finding] = []

    # 1. HackerTarget WHOIS (keyless raw text)
    raw_whois = ""
    try:
        ht_resp = await client.get_json(
            "https://api.hackertarget.com/whois/",
            params={"q": domain},
            timeout=5.0,
        )
        if isinstance(ht_resp, str) and len(ht_resp) > 50:
            raw_whois = ht_resp
    except Exception:
        pass

    if not raw_whois:
        # Fallback: rdap.org
        try:
            rdap_data = await client.get_json(
                "https://rdap.org/domain/" + domain,
                timeout=5.0,
            )
            if isinstance(rdap_data, dict):
                # Convert RDAP to pseudo-WHOIS text
                for entity in (rdap_data.get("entities") or []):
                    vcards = entity.get("vcardArray") or []
                    if len(vcards) > 1:
                        for entry in vcards[1]:
                            field_type = entry[0] if entry else ""
                            value = entry[3] if len(entry) > 3 else ""
                            if field_type == "email" and isinstance(value, str):
                                raw_whois += "Registrant Email: " + value + "\n"
                            elif field_type == "fn" and isinstance(value, str):
                                raw_whois += "Registrant Name: " + value + "\n"
                            elif field_type == "org" and isinstance(value, str):
                                raw_whois += "Registrant Organization: " + value + "\n"
                            elif field_type == "tel" and isinstance(value, str):
                                raw_whois += "Registrant Phone: " + value + "\n"
        except Exception:
            pass

    if raw_whois:
        is_privacy = _is_privacy_proxy(raw_whois)

        # Registrant Name
        name_m = re.search(
            r'Registrant\s+Name\s*:\s*(.+)', raw_whois, re.I)
        if name_m:
            reg_name = name_m.group(1).strip()
            if reg_name and not _is_privacy_proxy(reg_name):
                findings.append(Finding(
                    kind="identity", source="whois_deep",
                    title="WHOIS registrant name: " + reg_name,
                    url="https://who.is/whois/" + domain,
                    snippet="WHOIS Registrant Name=" + reg_name + " for " + domain,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": reg_name},
                ))

        # Registrant Email
        email_m = re.search(
            r'Registrant\s+Email\s*:\s*([a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,})',
            raw_whois, re.I)
        if not email_m:
            # Catch-all email in WHOIS
            emails = _EMAIL_RE.findall(raw_whois)
            for em in emails:
                if not _is_privacy_proxy(em) and not em.lower().endswith(
                        ("@icann.org", "@apnic.net", "@arin.net", "@ripe.net",
                         "@example.com", "@domain.com")):
                    email_m = type('M', (), {'group': lambda self, n: em})()
                    break

        if email_m:
            reg_email = email_m.group(1).lower()
            if not _is_privacy_proxy(reg_email):
                findings.append(Finding(
                    kind="identity", source="whois_deep",
                    title="WHOIS registrant email: " + reg_email,
                    url="https://who.is/whois/" + domain,
                    snippet="WHOIS Registrant Email=" + reg_email + " for " + domain,
                    evidence="profile_page", tier=1,
                    data={"class": "email", "value": reg_email},
                    emit_lead={"kind": "email", "value": reg_email},
                ))

        # Registrant Organization
        org_m = re.search(
            r'Registrant\s+Org(?:anization)?\s*:\s*(.+)', raw_whois, re.I)
        if org_m:
            org = org_m.group(1).strip()
            if org and not _is_privacy_proxy(org):
                findings.append(Finding(
                    kind="identity", source="whois_deep",
                    title="WHOIS organization: " + org,
                    url="https://who.is/whois/" + domain,
                    snippet="WHOIS Registrant Organization=" + org + " for " + domain,
                    evidence="profile_page", tier=1,
                    data={"class": "employer", "value": org},
                ))

        # Registrant Phone
        phone_m = _PHONE_RE.search(raw_whois)
        if phone_m:
            phone = re.sub(r'[^\d+]', '', phone_m.group(1))
            if len(phone) >= 7:
                findings.append(Finding(
                    kind="identity", source="whois_deep",
                    title="WHOIS registrant phone: " + phone,
                    url="https://who.is/whois/" + domain,
                    snippet="WHOIS Registrant Phone=" + phone + " for " + domain,
                    evidence="profile_page", tier=1,
                    data={"class": "phone", "value": phone},
                ))

        # Privacy proxy notice
        if is_privacy and not findings:
            findings.append(Finding(
                kind="signal", source="whois_deep",
                title="WHOIS: " + domain + " uses privacy protection",
                url="https://who.is/whois/" + domain,
                snippet="WHOIS privacy proxy detected for " + domain
                        + " — registrant identity hidden",
                evidence="profile_page", tier=2,
                data={"class": "metric", "value": "whois_privacy=true"},
            ))

    # 2. SpyOnWeb: domains on same server/IP (pivot)
    try:
        spy_data = await client.get_json(
            "https://api.spyonweb.com/v1/domain/" + domain,
            params={"access_token": "default"},
            timeout=4.0,
        )
        if isinstance(spy_data, dict) and spy_data.get("status") == "found":
            result = spy_data.get("result") or {}
            dom_data = result.get(domain) or {}
            items = dom_data.get("items") or {}
            # Related domains (share analytics/adsense IDs)
            if isinstance(items, dict):
                rel_domains = list(items.keys())[:5]
                if rel_domains:
                    findings.append(Finding(
                        kind="signal", source="whois_deep",
                        title="SpyOnWeb: " + str(len(rel_domains)) + " co-hosted domains with " + domain,
                        url="https://spyonweb.com/" + domain,
                        snippet="SpyOnWeb related domains=" + ", ".join(rel_domains[:3]),
                        evidence="profile_page", tier=2,
                        data={"class": "metric",
                              "value": "co_hosted_domains=" + ",".join(rel_domains[:3])},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="whois_deep: no WHOIS identity data for " + domain)
    return ModuleResult(findings=findings)
