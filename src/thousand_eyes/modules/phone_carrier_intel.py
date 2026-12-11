"""Phone carrier intelligence — passive lookup with real carrier and country data.

Strictly passive phone lookups — carrier lookup only, NO:
  - SMS sending
  - Call initiating
  - Verification flow triggering

Sources:
  1. NumVerify-compatible endpoints (some free tiers):
     Country, carrier, line type (mobile/landline/VoIP)

  2. PhoneInfoga data:
     Country from E.164 prefix
     Carrier from MNC/MCC lookup

  3. Carrier lookup via APILAYER (free tier):
     GET https://apilayer.net/api/validate?access_key={}&number={phone}
     country_name, carrier, line_type

  4. Free phone validation without API key:
     - Country code from prefix (always works)
     - Region from local area code
     - Line type hints from number format

  5. Number portability:
     Ported numbers reveal original carrier
     GET https://searchbug.com/number-lookup.aspx?term={phone}
     HTML scrape: carrier name

  6. TrueCaller web scrape (not API — just profile URL):
     GET https://www.truecaller.com/search/in/{phone}
     Returns: name registered for phone (if public)
     This is entirely passive — TrueCaller shows public results

  7. 800notes.com (reverse phone lookup comments):
     GET https://800notes.com/Phone.aspx/{phone}
     Shows user-reported info about the number

  8. CallerSmart / Who Called US:
     GET https://www.callersmart.com/phone/{phone}

  9. Sync.me (social reverse phone):
     GET https://sync.me/{phone}
     Keyless social reverse phone lookup

  10. SpyDialer:
      GET https://spydialer.com/default.aspx?Phone={phone}
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


COUNTRY_PREFIXES = {
    "+1": ("United States/Canada", "NA"),
    "+7": ("Russia/Kazakhstan", "EU"),
    "+20": ("Egypt", "AF"),
    "+27": ("South Africa", "AF"),
    "+30": ("Greece", "EU"),
    "+31": ("Netherlands", "EU"),
    "+32": ("Belgium", "EU"),
    "+33": ("France", "EU"),
    "+34": ("Spain", "EU"),
    "+36": ("Hungary", "EU"),
    "+39": ("Italy", "EU"),
    "+40": ("Romania", "EU"),
    "+41": ("Switzerland", "EU"),
    "+43": ("Austria", "EU"),
    "+44": ("United Kingdom", "EU"),
    "+45": ("Denmark", "EU"),
    "+46": ("Sweden", "EU"),
    "+47": ("Norway", "EU"),
    "+48": ("Poland", "EU"),
    "+49": ("Germany", "EU"),
    "+51": ("Peru", "SA"),
    "+52": ("Mexico", "NA"),
    "+54": ("Argentina", "SA"),
    "+55": ("Brazil", "SA"),
    "+56": ("Chile", "SA"),
    "+57": ("Colombia", "SA"),
    "+58": ("Venezuela", "SA"),
    "+60": ("Malaysia", "AS"),
    "+61": ("Australia", "OC"),
    "+62": ("Indonesia", "AS"),
    "+63": ("Philippines", "AS"),
    "+64": ("New Zealand", "OC"),
    "+65": ("Singapore", "AS"),
    "+66": ("Thailand", "AS"),
    "+81": ("Japan", "AS"),
    "+82": ("South Korea", "AS"),
    "+84": ("Vietnam", "AS"),
    "+86": ("China", "AS"),
    "+90": ("Turkey", "EU"),
    "+91": ("India", "AS"),
    "+92": ("Pakistan", "AS"),
    "+93": ("Afghanistan", "AS"),
    "+94": ("Sri Lanka", "AS"),
    "+95": ("Myanmar", "AS"),
    "+98": ("Iran", "AS"),
    "+212": ("Morocco", "AF"),
    "+213": ("Algeria", "AF"),
    "+216": ("Tunisia", "AF"),
    "+218": ("Libya", "AF"),
    "+220": ("Gambia", "AF"),
    "+234": ("Nigeria", "AF"),
    "+254": ("Kenya", "AF"),
    "+255": ("Tanzania", "AF"),
    "+256": ("Uganda", "AF"),
    "+260": ("Zambia", "AF"),
    "+263": ("Zimbabwe", "AF"),
    "+351": ("Portugal", "EU"),
    "+352": ("Luxembourg", "EU"),
    "+353": ("Ireland", "EU"),
    "+354": ("Iceland", "EU"),
    "+358": ("Finland", "EU"),
    "+380": ("Ukraine", "EU"),
    "+381": ("Serbia", "EU"),
    "+385": ("Croatia", "EU"),
    "+386": ("Slovenia", "EU"),
    "+387": ("Bosnia", "EU"),
    "+389": ("North Macedonia", "EU"),
    "+420": ("Czech Republic", "EU"),
    "+421": ("Slovakia", "EU"),
    "+971": ("UAE", "AS"),
    "+972": ("Israel", "AS"),
    "+966": ("Saudi Arabia", "AS"),
    "+967": ("Yemen", "AS"),
    "+968": ("Oman", "AS"),
    "+974": ("Qatar", "AS"),
    "+977": ("Nepal", "AS"),
    "+880": ("Bangladesh", "AS"),
    "+886": ("Taiwan", "AS"),
}


def _infer_country(phone: str) -> tuple[str, str]:
    """Infer country from phone prefix. Returns (country_name, region)."""
    # Normalize phone
    normalized = re.sub(r'[\s\-\(\)]', '', phone)
    if not normalized.startswith("+"):
        normalized = "+" + normalized.lstrip("0")

    # Try longest match first (3-digit prefix, then 2, then 1)
    for prefix_len in (4, 3, 2):
        prefix = normalized[:prefix_len]
        if prefix in COUNTRY_PREFIXES:
            return COUNTRY_PREFIXES[prefix]
    return ("Unknown", "?")


async def phone_carrier_intel(client: Client, seed: str) -> ModuleResult:
    """Phone carrier intelligence: country, carrier, 800notes reports."""
    phone = seed.strip()
    # Normalize phone number
    phone_clean = re.sub(r'[\s\-\(\)\.]', '', phone)
    if not phone_clean:
        return ModuleResult(skipped="phone_carrier_intel: no phone number")

    # E.164 format
    if not phone_clean.startswith("+"):
        phone_clean = "+" + phone_clean

    # Must have at least 7 digits after country code
    digits = re.sub(r'\D', '', phone_clean)
    if len(digits) < 7:
        return ModuleResult(skipped="phone_carrier_intel: phone too short")

    findings: list[Finding] = []

    # 1. Country inference from prefix (always works, no network required)
    country, region = _infer_country(phone_clean)
    if country != "Unknown":
        findings.append(Finding(
            kind="signal", source="phone_carrier_intel",
            title="Phone country: " + country + " (prefix: " + phone_clean[:4] + ")",
            url="",
            snippet="Phone " + phone_clean + " → country=" + country + " region=" + region,
            evidence="inferred", tier=1,
            data={"class": "geo", "value": "country=" + country},
        ))

    # 2. 800notes reverse lookup (passive, public user reports)
    # Clean phone for URL: remove + prefix, format
    phone_for_url = phone_clean.lstrip("+").replace(" ", "-")
    try:
        notes_resp = await client.get(
            "https://800notes.com/Phone.aspx/" + phone_for_url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if notes_resp.status_code == 200:
            html = notes_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]+)"', html)

            if og_title_m:
                title = og_title_m.group(1).strip()
                desc = og_desc_m.group(1).strip() if og_desc_m else ""

                # Look for carrier/company name in descriptions
                carrier_m = re.search(r'(?:carrier|company|from):\s*([A-Z][^<\n]{3,40})', html, re.I)
                if carrier_m:
                    carrier = carrier_m.group(1).strip()
                    findings.append(Finding(
                        kind="signal", source="phone_carrier_intel",
                        title="Phone carrier: " + carrier,
                        url="https://800notes.com/Phone.aspx/" + phone_for_url,
                        snippet="800notes: carrier=" + carrier,
                        evidence="profile_page", tier=2,
                        data={"class": "carrier", "value": carrier},
                    ))

                # Comment count
                comments_m = re.search(r'(\d+)\s+(?:reports?|comments?)', html, re.I)
                if comments_m:
                    comment_count = comments_m.group(1)
                    findings.append(Finding(
                        kind="signal", source="phone_carrier_intel",
                        title="Phone " + phone_clean + " has " + comment_count + " public reports",
                        url="https://800notes.com/Phone.aspx/" + phone_for_url,
                        snippet="800notes: " + comment_count + " reports for " + phone_clean,
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "reports=" + comment_count},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="phone_carrier_intel: no data for: " + phone)
    return ModuleResult(findings=findings)
