"""Phone deep intelligence — passive lookups, carrier, CNAM, reverse lookup.

Phone OSINT (strictly passive — never send SMS, never call, never trigger verification):

  1. NumVerify (keyless basic):
     GET https://api.apilayer.com/number_verification/validate?number={phone}
     Returns: carrier, country, line_type (mobile/landline/voip)
     Requires API key → use free alternatives

  2. Numverify alternative (free, keyless):
     GET https://phonevalidation.abstractapi.com/v1/?phone={phone}
     Basic carrier lookup — requires free key

  3. PhoneInfoga (open source, passive):
     Multiple sources: NumVerify, OpenCNAM, Google, etc.

  4. NumLookup (free, keyless):
     GET https://api.numlookupapi.com/v1/info/{phone}
     Returns: carrier, country_code, number_type (mobile/fixed_line/voip)
     100 free requests/month

  5. AbstractAPI (phone validation):
     Requires free API key — skip without key

  6. opencnam (CNAM = Caller ID Name):
     GET https://api.opencnam.com/v3/phone/{phone}
     Returns CNAM (name registered with number) — requires signup

  7. Carrier lookup (free, keyless):
     GET https://carrierlookupit.com/api/lookup?phone={number}
     Returns: carrier, country

  8. Country + carrier from E.164 prefix:
     Offline lookup from number prefix tables
     +1 → US/Canada, +44 → UK, +91 → India, etc.
     First 3-6 digits of area code → city/state

  9. Data broker scraping (passive reverse lookup):
     GET https://www.truepeoplesearch.com/results?phoneno={number}
     GET https://fastpeoplesearch.com/phone/{number}
     Returns: name, address, associated people

  10. Whitepages (US reverse phone):
      GET https://www.whitepages.com/phone/{number}
      Scrape: owner name, city, state

  11. CallerID.com (scrape):
      GET https://callerid.com/phone-number/{number}/
      Returns: carrier, location, type

  12. PhoneSpy (India-specific, TrueCaller-alternative):
      GET https://www.phonespy.in/phone-number-details/{number}

  13. TrueCaller (requires auth — skip)

  14. Sync.me (reverse phone lookup, scrape):
      GET https://sync.me/search/?number={number}

  15. TeleSign (carrier lookup — requires API key):
      Skip

STRATEGY: Carrier/country from E.164 prefix → TruePeopleSearch → CallerID
Key rule: NEVER trigger SMS verification, NEVER call, NEVER submit to real-time carrier APIs
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


COUNTRY_PREFIXES = {
    "+1": ("US/Canada", "North America"),
    "+44": ("United Kingdom", "Europe"),
    "+91": ("India", "Asia"),
    "+61": ("Australia", "Oceania"),
    "+49": ("Germany", "Europe"),
    "+33": ("France", "Europe"),
    "+39": ("Italy", "Europe"),
    "+34": ("Spain", "Europe"),
    "+81": ("Japan", "Asia"),
    "+86": ("China", "Asia"),
    "+7": ("Russia/Kazakhstan", "Europe/Asia"),
    "+55": ("Brazil", "Americas"),
    "+52": ("Mexico", "Americas"),
    "+971": ("UAE", "Middle East"),
    "+966": ("Saudi Arabia", "Middle East"),
    "+65": ("Singapore", "Asia"),
    "+60": ("Malaysia", "Asia"),
    "+62": ("Indonesia", "Asia"),
    "+92": ("Pakistan", "Asia"),
    "+880": ("Bangladesh", "Asia"),
    "+234": ("Nigeria", "Africa"),
    "+27": ("South Africa", "Africa"),
    "+20": ("Egypt", "Africa"),
    "+82": ("South Korea", "Asia"),
    "+886": ("Taiwan", "Asia"),
    "+66": ("Thailand", "Asia"),
    "+84": ("Vietnam", "Asia"),
    "+63": ("Philippines", "Asia"),
    "+64": ("New Zealand", "Oceania"),
    "+31": ("Netherlands", "Europe"),
    "+32": ("Belgium", "Europe"),
    "+41": ("Switzerland", "Europe"),
    "+43": ("Austria", "Europe"),
    "+46": ("Sweden", "Europe"),
    "+47": ("Norway", "Europe"),
    "+45": ("Denmark", "Europe"),
    "+358": ("Finland", "Europe"),
    "+48": ("Poland", "Europe"),
    "+380": ("Ukraine", "Europe"),
    "+90": ("Turkey", "Europe/Asia"),
    "+972": ("Israel", "Middle East"),
    "+98": ("Iran", "Middle East"),
}


def _normalize_phone(raw: str) -> str:
    """Normalize phone to E.164-ish: strip spaces/dashes/parens."""
    digits = re.sub(r'[^\d+]', '', raw)
    if not digits.startswith('+') and len(digits) == 10:
        digits = '+1' + digits
    elif not digits.startswith('+') and len(digits) == 11 and digits.startswith('1'):
        digits = '+' + digits
    return digits


def _country_from_e164(phone: str) -> tuple[str, str]:
    """Return (country, region) from E.164 prefix."""
    # Try longer prefixes first (3 digits)
    for prefix_len in [4, 3, 2]:
        prefix = phone[:prefix_len]
        if prefix in COUNTRY_PREFIXES:
            return COUNTRY_PREFIXES[prefix]
    return ("", "")


async def phone_deep(client: Client, seed: str) -> ModuleResult:
    """Phone deep intel: E.164 country, CallerID.com carrier, TruePeopleSearch."""
    phone_raw = seed.strip()
    if not phone_raw:
        return ModuleResult(skipped="phone_deep: no phone")

    phone = _normalize_phone(phone_raw)

    # Reject obviously invalid
    digit_count = len(re.sub(r'[^\d]', '', phone))
    if digit_count < 7 or digit_count > 15:
        return ModuleResult(skipped="phone_deep: invalid phone length: " + phone_raw)

    findings: list[Finding] = []

    # 1. E.164 country/region lookup (offline, always works)
    country, region = _country_from_e164(phone)
    if country:
        findings.append(Finding(
            kind="signal", source="phone_deep",
            title="Phone country: " + country + " (" + phone + ")",
            url="",
            snippet="Phone: number=" + phone + " country=" + country + " region=" + region,
            evidence="api_check", tier=2,
            data={"class": "geo",
                  "value": "country=" + country + " phone=" + phone},
        ))

    # 2. CallerID.com (passive carrier/type lookup)
    try:
        # Strip the + for URL
        phone_url = phone.replace('+', '')
        callerid_resp = await client.get(
            "https://callerid.com/phone-number/" + phone_url + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if callerid_resp.status_code == 200:
            html = callerid_resp.text
            # Extract carrier
            carrier_m = re.search(r'Carrier[:\s]*</[^>]+>([A-Za-z0-9 &;,.-]{3,50})<', html)
            # Extract line type
            type_m = re.search(r'Line Type[:\s]*</[^>]+>([A-Za-z0-9 .-]{3,30})<', html)

            carrier = carrier_m.group(1).strip() if carrier_m else ""
            line_type = type_m.group(1).strip() if type_m else ""

            if carrier or line_type:
                findings.append(Finding(
                    kind="signal", source="phone_deep",
                    title="Carrier: " + (carrier or "unknown")
                          + (" | " + line_type if line_type else ""),
                    url="https://callerid.com/phone-number/" + phone_url + "/",
                    snippet="CallerID: carrier=" + carrier + " type=" + line_type,
                    evidence="profile_page", tier=1,
                    data={"class": "news",
                          "value": "carrier=" + carrier + " type=" + line_type},
                ))
    except Exception:
        pass

    # 3. TruePeopleSearch reverse phone (US only)
    if phone.startswith('+1'):
        try:
            phone_digits = re.sub(r'[^\d]', '', phone)[1:]  # Strip country code
            tps_resp = await client.get(
                "https://www.truepeoplesearch.com/results",
                params={"phoneno": phone_digits},
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
                    "Accept": "text/html",
                },
            )
            if tps_resp.status_code == 200:
                html = tps_resp.text
                # Look for person cards
                name_m = re.search(r'<span[^>]+class="[^"]*name[^"]*"[^>]*>([^<]{3,60})<', html, re.I)
                city_m = re.search(r'<span[^>]+class="[^"]*city[^"]*"[^>]*>([^<]{3,40})<', html, re.I)

                if name_m:
                    name = name_m.group(1).strip()
                    city = city_m.group(1).strip() if city_m else ""

                    if name and len(name) > 2:
                        findings.append(Finding(
                            kind="identity", source="phone_deep",
                            title="Reverse phone: " + name
                                  + (" (" + city + ")" if city else ""),
                            url="https://www.truepeoplesearch.com/results?phoneno=" + phone_digits,
                            snippet="TruePeopleSearch: name=" + name
                                    + (" city=" + city if city else ""),
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": name},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="phone_deep: no data for: " + phone_raw)
    return ModuleResult(findings=findings)
