"""Phone number OSINT — carrier, country, line type, and reverse lookup.

Strictly passive: carrier lookup only. Never sends SMS, never calls, never triggers
verification flows.
"""
from __future__ import annotations
import re

from ..http import Client
from ..models import Finding, ModuleResult

# Phone number patterns
_PHONE_RE = re.compile(r'\+?[\d\s\-\.\(\)]{7,15}')
_CLEAN_RE = re.compile(r'[^\d+]')


def _clean(phone: str) -> str:
    """Strip to digits+leading+, normalize."""
    p = phone.strip()
    if p.startswith("+"):
        return "+" + re.sub(r"[^\d]", "", p[1:])
    return re.sub(r"[^\d]", "", p)


async def phone_number_intel(client: Client, seed: str) -> ModuleResult:
    """Phone OSINT: carrier, country, line type, format validation, Truecaller web check."""
    phone = seed.strip()
    if not phone:
        return ModuleResult(skipped="phone_number_intel: no phone")

    cleaned = _clean(phone)
    if len(cleaned.lstrip("+")) < 7:
        return ModuleResult(skipped="phone_number_intel: too short")

    findings: list[Finding] = []

    # 1. NumLookupAPI (keyless, free tier)
    try:
        resp = await client.get(
            f"https://api.numlookupapi.com/v1/validate/{cleaned}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("valid"):
                carrier = data.get("carrier", "")
                country = data.get("country_name", "")
                country_code = data.get("country_code", "")
                line_type = data.get("line_type", "")
                local_fmt = data.get("local_format", "")
                intl_fmt = data.get("international_format", "")

                findings.append(Finding(
                    kind="phone", source="phone_number_intel",
                    title=f"Phone: {intl_fmt or cleaned} — {country} {carrier}",
                    url=f"https://api.numlookupapi.com/v1/validate/{cleaned}",
                    snippet=f"Phone: {intl_fmt or cleaned} | Country={country} ({country_code}) | Carrier={carrier} | Type={line_type}",
                    evidence="api_keyed", tier=1,
                    data={"class": "phone", "value": intl_fmt or cleaned,
                          "carrier": carrier, "country": country,
                          "country_code": country_code, "line_type": line_type,
                          "local_format": local_fmt},
                ))
    except Exception:
        pass

    # 2. Truecaller web lookup (public profile pages)
    try:
        # Truecaller has country-specific search
        country_prefix = cleaned.lstrip("+")[:2] if cleaned.startswith("+") else "91"
        tc_resp = await client.get(
            f"https://www.truecaller.com/search/in/{cleaned.lstrip('+')}",
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)",
                "Accept": "text/html",
            },
        )
        if tc_resp.status_code == 200:
            html = tc_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            # Pattern: "Name - Truecaller" or "Name | Truecaller"
            tc_name = re.sub(r'\s*[-–|]\s*Truecaller.*$', '', og_title, flags=re.IGNORECASE).strip()

            if tc_name and "truecaller" not in tc_name.lower() and len(tc_name) > 2:
                findings.append(Finding(
                    kind="identity", source="phone_number_intel",
                    title=f"Truecaller: {cleaned} → {tc_name}",
                    url=f"https://www.truecaller.com/search/in/{cleaned.lstrip('+')}",
                    snippet=f"Truecaller: phone={cleaned} name={tc_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "truecaller",
                          "value": cleaned, "real_name": tc_name},
                    emit_lead={"kind": "name", "value": tc_name},
                ))
    except Exception:
        pass

    # 3. Sync.me public search
    try:
        sync_resp = await client.get(
            f"https://sync.me/search/?q={cleaned}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sync_resp.status_code == 200:
            html2 = sync_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            sm_name = re.sub(r'\s*[-–|]\s*sync\.me.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sm_name and "sync.me" not in sm_name.lower() and len(sm_name) > 2:
                findings.append(Finding(
                    kind="identity", source="phone_number_intel",
                    title=f"Sync.me: {cleaned} → {sm_name}",
                    url=f"https://sync.me/search/?q={cleaned}",
                    snippet=f"Sync.me: phone={cleaned} name={sm_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "syncme",
                          "value": cleaned, "real_name": sm_name},
                    emit_lead={"kind": "name", "value": sm_name},
                ))
    except Exception:
        pass

    # 4. phone-lookup via searchpeoplefree
    try:
        spf_resp = await client.get(
            f"https://www.searchpeoplefree.com/phone/{cleaned.lstrip('+')}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if spf_resp.status_code == 200:
            html3 = spf_resp.text
            # Look for name in h1/h2
            h1_m = re.search(r'<h[12][^>]*>([^<]+)</h[12]>', html3, re.IGNORECASE)
            h1_text = h1_m.group(1).strip() if h1_m else ""
            # Look for phone patterns in the page
            phones_found = set()
            for m in re.finditer(r'\(?\d{3}\)?[\s\-\.]\d{3}[\s\-\.]\d{4}', html3):
                phones_found.add(m.group(0).strip())

            if h1_text and len(h1_text) > 3 and not any(c.isdigit() for c in h1_text):
                findings.append(Finding(
                    kind="identity", source="phone_number_intel",
                    title=f"PeopleFree: {cleaned} → {h1_text}",
                    url=f"https://www.searchpeoplefree.com/phone/{cleaned.lstrip('+')}",
                    snippet=f"SearchPeopleFree: phone={cleaned} name={h1_text}",
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "searchpeoplefree",
                          "value": cleaned, "real_name": h1_text},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"phone_number_intel: no data for {phone}")
    return ModuleResult(findings=findings)
