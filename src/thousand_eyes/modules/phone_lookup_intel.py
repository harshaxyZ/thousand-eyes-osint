"""Reverse phone lookup — carrier, country, name, and social links from a phone number."""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client
from ..models import Finding, ModuleResult


def _normalise(phone: str) -> str:
    """Strip to digits; prepend + if starts with country code."""
    digits = re.sub(r'\D', '', phone.strip())
    if phone.strip().startswith('+'):
        return '+' + digits
    return digits


async def phone_lookup_intel(client: Client, seed: str) -> ModuleResult:
    """Reverse phone lookup: carrier, country, line type, and owner name from public APIs."""
    phone = seed.strip()
    if not re.search(r'\d{7,}', phone):
        return ModuleResult(skipped="phone_lookup_intel: not a phone number")

    normalised = _normalise(phone)
    findings: list[Finding] = []

    # 1. NumLookupAPI — free tier, no key needed for basic validation
    try:
        resp = await client.get(
            f"https://api.numlookupapi.com/v1/validate/{urllib.parse.quote(normalised)}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            try:
                data = resp.json()
            except Exception:
                data = {}
            if isinstance(data, dict) and data.get("valid"):
                carrier = data.get("carrier", "")
                country = data.get("country_code", "")
                line_type = data.get("line_type", "")
                national = data.get("national_format", normalised)
                findings.append(Finding(
                    kind="phone",
                    source="phone_lookup_intel",
                    title=f"Phone {national} → {country} {carrier} ({line_type})",
                    url=f"https://api.numlookupapi.com/v1/validate/{urllib.parse.quote(normalised)}",
                    snippet=f"phone_lookup_intel: number={national} carrier={carrier} country={country} line_type={line_type}",
                    evidence="page_check",
                    tier=1,
                    data={
                        "class": "phone",
                        "value": normalised,
                        "national": national,
                        "carrier": carrier,
                        "country": country,
                        "line_type": line_type,
                    },
                ))
    except Exception:
        pass

    # 2. AbstractAPI phone validation (free tier — 250 reqs/month keyless in some configs)
    try:
        resp2 = await client.get(
            f"https://phonevalidation.abstractapi.com/v1/?phone={urllib.parse.quote(normalised)}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp2.status_code == 200:
            try:
                d2 = resp2.json()
            except Exception:
                d2 = {}
            if isinstance(d2, dict) and d2.get("valid"):
                carrier2 = d2.get("carrier", "")
                country2 = (d2.get("country") or {}).get("name", "")
                if carrier2 or country2:
                    findings.append(Finding(
                        kind="phone",
                        source="phone_lookup_intel",
                        title=f"AbstractAPI: {normalised} → {country2} / {carrier2}",
                        url="",
                        snippet=f"AbstractAPI: number={normalised} carrier={carrier2} country={country2}",
                        evidence="page_check",
                        tier=2,
                        data={"class": "phone", "value": normalised, "carrier": carrier2, "country": country2},
                    ))
    except Exception:
        pass

    # 3. Sync.me public search — may expose name
    try:
        digits = re.sub(r'\D', '', normalised)
        resp3 = await client.get(
            f"https://sync.me/search/?q={urllib.parse.quote(normalised)}",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        if resp3.status_code == 200:
            html = resp3.text
            og_title = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
            og_desc = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]+)"', html, re.I)
            title_text = og_title.group(1).strip() if og_title else ""
            desc_text = og_desc.group(1).strip() if og_desc else ""
            # sync.me titles: "John Doe | Sync.ME" or "Phone Number Lookup"
            name_m = re.sub(r'\s*\|\s*Sync\.ME.*$', '', title_text, flags=re.I).strip()
            if name_m and 'lookup' not in name_m.lower() and 'search' not in name_m.lower() and len(name_m) > 2:
                findings.append(Finding(
                    kind="identity",
                    source="phone_lookup_intel",
                    title=f"Sync.me: {normalised} → {name_m}",
                    url=f"https://sync.me/search/?q={urllib.parse.quote(normalised)}",
                    snippet=f"Sync.me reverse lookup: phone={normalised} name={name_m} desc={desc_text[:120]}",
                    evidence="page_check",
                    tier=1,
                    data={"class": "identity", "platform": "sync_me", "value": normalised, "real_name": name_m},
                ))
    except Exception:
        pass

    # 4. Truecaller public page (India-centric, often exposes name + operator)
    try:
        digits4 = re.sub(r'\D', '', normalised)
        # Truecaller web lookup (public, no login needed for basic info)
        resp4 = await client.get(
            f"https://www.truecaller.com/search/in/{digits4}",
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        if resp4.status_code == 200:
            html4 = resp4.text
            og4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.I)
            if og4:
                tc_title = og4.group(1).strip()
                tc_name = re.sub(r'\s*[-–|]\s*Truecaller.*$', '', tc_title, flags=re.I).strip()
                if tc_name and 'truecaller' not in tc_name.lower() and len(tc_name) > 2:
                    findings.append(Finding(
                        kind="identity",
                        source="phone_lookup_intel",
                        title=f"Truecaller: {normalised} → {tc_name}",
                        url=f"https://www.truecaller.com/search/in/{digits4}",
                        snippet=f"Truecaller: phone={normalised} name={tc_name}",
                        evidence="page_check",
                        tier=1,
                        data={"class": "identity", "platform": "truecaller", "value": normalised, "real_name": tc_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"phone_lookup_intel: no data for {phone}")
    return ModuleResult(findings=findings)
