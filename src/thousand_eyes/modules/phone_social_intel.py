"""Phone → social accounts — find social profiles and owner identity from a phone number."""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client
from ..models import Finding, ModuleResult


def _digits(phone: str) -> str:
    return re.sub(r'\D', '', phone.strip())


async def phone_social_intel(client: Client, seed: str) -> ModuleResult:
    """Find social accounts and real name linked to a phone number via public lookups."""
    phone = seed.strip()
    if not re.search(r'\d{7,}', phone):
        return ModuleResult(skipped="phone_social_intel: not a phone number")

    d = _digits(phone)
    # Normalise: if Indian number without +91, detect and add
    if len(d) == 10 and d[0] in '6789':
        normalised = '+91' + d
    elif len(d) == 12 and d[:2] == '91':
        normalised = '+' + d
    else:
        normalised = ('+' + d) if not phone.startswith('+') else phone.strip()

    findings: list[Finding] = []

    # 1. NumLookupAPI — carrier + line type (keyless)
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
                    source="phone_social_intel",
                    title=f"Phone {national}: {carrier} ({country}, {line_type})",
                    url=f"https://api.numlookupapi.com/v1/validate/{urllib.parse.quote(normalised)}",
                    snippet=f"phone_social_intel: number={national} carrier={carrier} country={country} type={line_type}",
                    evidence="page_check",
                    tier=1,
                    data={"class": "phone", "value": normalised, "national": national,
                          "carrier": carrier, "country": country, "line_type": line_type},
                ))
    except Exception:
        pass

    # 2. Truecaller web (India-focused, real name often exposed)
    try:
        resp2 = await client.get(
            f"https://www.truecaller.com/search/in/{d}",
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
                              "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
            },
        )
        if resp2.status_code == 200:
            html2 = resp2.text
            og = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.I)
            if og:
                tc = re.sub(r'\s*[-–|]\s*Truecaller.*$', '', og.group(1), flags=re.I).strip()
                if tc and 'truecaller' not in tc.lower() and len(tc) > 2:
                    findings.append(Finding(
                        kind="identity",
                        source="phone_social_intel",
                        title=f"Truecaller: {normalised} → {tc}",
                        url=f"https://www.truecaller.com/search/in/{d}",
                        snippet=f"Truecaller: phone={normalised} name={tc}",
                        evidence="page_check",
                        tier=1,
                        data={"class": "identity", "platform": "truecaller",
                              "value": normalised, "real_name": tc},
                    ))
    except Exception:
        pass

    # 3. Sync.me public lookup
    try:
        resp3 = await client.get(
            f"https://sync.me/search/?q={urllib.parse.quote(normalised)}",
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        if resp3.status_code == 200:
            html3 = resp3.text
            og3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.I)
            if og3:
                sm = re.sub(r'\s*\|\s*Sync\.ME.*$', '', og3.group(1), flags=re.I).strip()
                if sm and 'lookup' not in sm.lower() and 'search' not in sm.lower() and len(sm) > 2:
                    findings.append(Finding(
                        kind="identity",
                        source="phone_social_intel",
                        title=f"Sync.me: {normalised} → {sm}",
                        url=f"https://sync.me/search/?q={urllib.parse.quote(normalised)}",
                        snippet=f"Sync.me: phone={normalised} name={sm}",
                        evidence="page_check",
                        tier=1,
                        data={"class": "identity", "platform": "sync_me",
                              "value": normalised, "real_name": sm},
                    ))
    except Exception:
        pass

    # 4. Telegram t.me by phone (checks if phone resolves to a Telegram user via public link)
    try:
        # Telegram doesn't expose phone lookups publicly, but check t.me/+<phone>
        tg_url = f"https://t.me/+{d}"
        resp4 = await client.get(
            tg_url,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp4.status_code == 200:
            html4 = resp4.text
            tg_name_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.I)
            if tg_name_m:
                tg_name = tg_name_m.group(1).strip()
                if 'telegram' not in tg_name.lower() and len(tg_name) > 2 and 'join' not in tg_name.lower():
                    findings.append(Finding(
                        kind="identity",
                        source="phone_social_intel",
                        title=f"Telegram: +{d} → {tg_name}",
                        url=tg_url,
                        snippet=f"Telegram: phone=+{d} name={tg_name}",
                        evidence="page_check",
                        tier=1,
                        data={"class": "identity", "platform": "telegram",
                              "value": f"+{d}", "real_name": tg_name},
                    ))
    except Exception:
        pass

    # 5. WhatsApp business lookup (public API endpoint for number validation)
    try:
        # wa.me link — if the number has a WhatsApp account, the page renders differently
        wa_url = f"https://wa.me/{d}"
        resp5 = await client.get(
            wa_url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
        )
        if resp5.status_code == 200:
            html5 = resp5.text
            # WhatsApp pages for valid numbers show "Open WhatsApp" call-to-action
            if 'open whatsapp' in html5.lower() or 'api.whatsapp.com' in html5:
                findings.append(Finding(
                    kind="account",
                    source="phone_social_intel",
                    title=f"WhatsApp account exists for {normalised}",
                    url=wa_url,
                    snippet=f"WhatsApp: phone={normalised} has active account [wa.me link resolves]",
                    evidence="page_check",
                    tier=1,
                    data={"class": "account", "platform": "whatsapp", "value": normalised},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"phone_social_intel: no data for {phone}")
    return ModuleResult(findings=findings)
