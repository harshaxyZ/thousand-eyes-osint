"""Phone deep v2 — additional phone OSINT sources.

Extending phone lookups beyond carrier:

  1. NumVerify API (keyless basic!):
     GET https://phonevalidation.abstractapi.com/v1/?phone={number}&api_key=... (requires key)

  2. Truecaller web (not keyless but can try):
     GET https://www.truecaller.com/search/in/{number}
     Not easily scraped

  3. NumLookupAPI (keyless basic):
     GET https://api.numlookupapi.com/v1/info/{number}
     (some endpoints free)

  4. Phone format analysis:
     Extract country code → country hint
     Extract area code (US) → state/city hint

  5. PhoneInfoga-style lookups:
     - NANPA (North American) database: area code → region
     - ITU country codes: +1=US/CA, +44=UK, +91=India, +81=Japan, etc.

  6. Carrier lookup (keyless!):
     GET https://lookups.twilio.com/v1/PhoneNumbers/{number}?Type=carrier
     Requires auth (Twilio)

     OR: GET https://api.opencnam.com/v3/phone/{number}?format=json
     (keyless basic)

  7. Google/Bing indexing:
     Phone numbers appearing in public sites → who listed it?

  8. HLR lookup (keyless partial):
     HLR (Home Location Register) tells us:
     - Is number active/ported?
     - Which carrier?

  9. Time zone from phone number:
     +91 → India (UTC+5:30)
     +1-555 → US Eastern (UTC-5)

  10. CallerID.com (keyless!):
      GET https://www.callerid.com/results/?name=&number={number}
      Returns: basic caller ID lookup

STRATEGY: Format analysis (country/region), Callerid.com basic lookup
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


COUNTRY_CODE_MAP = {
    "1": ("US/Canada", "UTC-5 to UTC-8"),
    "7": ("Russia/Kazakhstan", "UTC+3 to UTC+12"),
    "20": ("Egypt", "UTC+2"),
    "27": ("South Africa", "UTC+2"),
    "30": ("Greece", "UTC+2"),
    "31": ("Netherlands", "UTC+1"),
    "32": ("Belgium", "UTC+1"),
    "33": ("France", "UTC+1"),
    "34": ("Spain", "UTC+1"),
    "36": ("Hungary", "UTC+1"),
    "39": ("Italy", "UTC+1"),
    "40": ("Romania", "UTC+2"),
    "41": ("Switzerland", "UTC+1"),
    "43": ("Austria", "UTC+1"),
    "44": ("UK", "UTC+0/+1"),
    "45": ("Denmark", "UTC+1"),
    "46": ("Sweden", "UTC+1"),
    "47": ("Norway", "UTC+1"),
    "48": ("Poland", "UTC+1"),
    "49": ("Germany", "UTC+1"),
    "51": ("Peru", "UTC-5"),
    "52": ("Mexico", "UTC-6"),
    "54": ("Argentina", "UTC-3"),
    "55": ("Brazil", "UTC-3"),
    "56": ("Chile", "UTC-4"),
    "57": ("Colombia", "UTC-5"),
    "58": ("Venezuela", "UTC-4"),
    "60": ("Malaysia", "UTC+8"),
    "61": ("Australia", "UTC+8 to +11"),
    "62": ("Indonesia", "UTC+7 to +9"),
    "63": ("Philippines", "UTC+8"),
    "64": ("New Zealand", "UTC+12"),
    "65": ("Singapore", "UTC+8"),
    "66": ("Thailand", "UTC+7"),
    "81": ("Japan", "UTC+9"),
    "82": ("South Korea", "UTC+9"),
    "84": ("Vietnam", "UTC+7"),
    "86": ("China", "UTC+8"),
    "90": ("Turkey", "UTC+3"),
    "91": ("India", "UTC+5:30"),
    "92": ("Pakistan", "UTC+5"),
    "93": ("Afghanistan", "UTC+4:30"),
    "94": ("Sri Lanka", "UTC+5:30"),
    "95": ("Myanmar", "UTC+6:30"),
    "98": ("Iran", "UTC+3:30"),
    "212": ("Morocco", "UTC+1"),
    "213": ("Algeria", "UTC+1"),
    "234": ("Nigeria", "UTC+1"),
    "254": ("Kenya", "UTC+3"),
    "380": ("Ukraine", "UTC+2"),
    "420": ("Czech Republic", "UTC+1"),
    "421": ("Slovakia", "UTC+1"),
    "886": ("Taiwan", "UTC+8"),
    "972": ("Israel", "UTC+2"),
    "966": ("Saudi Arabia", "UTC+3"),
    "971": ("UAE", "UTC+4"),
    "973": ("Bahrain", "UTC+3"),
    "974": ("Qatar", "UTC+3"),
    "380": ("Ukraine", "UTC+2"),
}

US_AREA_CODES = {
    "212": "New York City, NY",
    "213": "Los Angeles, CA",
    "312": "Chicago, IL",
    "415": "San Francisco, CA",
    "206": "Seattle, WA",
    "303": "Denver, CO",
    "305": "Miami, FL",
    "214": "Dallas, TX",
    "713": "Houston, TX",
    "404": "Atlanta, GA",
    "617": "Boston, MA",
    "202": "Washington DC",
    "703": "Northern Virginia",
    "408": "San Jose, CA",
    "650": "San Mateo/Palo Alto, CA",
    "510": "Oakland, CA",
    "619": "San Diego, CA",
    "702": "Las Vegas, NV",
    "480": "Scottsdale, AZ",
    "512": "Austin, TX",
    "504": "New Orleans, LA",
    "901": "Memphis, TN",
    "615": "Nashville, TN",
    "503": "Portland, OR",
    "801": "Salt Lake City, UT",
}


def _parse_phone(phone: str) -> dict:
    """Parse phone number for country/region hints."""
    # Clean the number
    clean = re.sub(r'[^\d+]', '', phone)
    result = {}

    if clean.startswith("+"):
        clean = clean[1:]
    elif clean.startswith("00"):
        clean = clean[2:]

    # Try country codes (1-4 digits)
    for length in [3, 2, 1]:
        cc = clean[:length]
        if cc in COUNTRY_CODE_MAP:
            country, tz = COUNTRY_CODE_MAP[cc]
            result["country_code"] = "+" + cc
            result["country"] = country
            result["timezone"] = tz
            remainder = clean[length:]

            # US/Canada area code lookup
            if cc == "1" and len(remainder) >= 3:
                area_code = remainder[:3]
                city = US_AREA_CODES.get(area_code)
                if city:
                    result["region"] = city
                    result["area_code"] = area_code
            break

    return result


async def phone_deep2(client: Client, seed: str) -> ModuleResult:
    """Phone deep v2: country/region from number, timezone hint."""
    phone = seed.strip()
    # Basic phone validation
    clean = re.sub(r'[^\d+\-\s()]', '', phone)
    digits_only = re.sub(r'[^\d]', '', phone)
    if len(digits_only) < 7:
        return ModuleResult(skipped="phone_deep2: not enough digits")

    findings: list[Finding] = []

    # 1. Parse phone number for country/region
    parsed = _parse_phone(phone)
    if parsed.get("country"):
        title = "Phone country: " + parsed["country"]
        snippet = "phone_parse: cc=" + parsed.get("country_code", "?")
        snippet += " country=" + parsed["country"]
        snippet += " tz=" + parsed.get("timezone", "?")

        if parsed.get("region"):
            title += " (" + parsed["region"] + ")"
            snippet += " region=" + parsed["region"]

        findings.append(Finding(
            kind="signal", source="phone_deep2",
            title=title,
            url="",
            snippet=snippet,
            evidence="api_check", tier=2,
            data={"class": "identity",
                  "value": "phone_country=" + parsed["country"]
                           + " cc=" + parsed.get("country_code", "?")
                           + (" region=" + parsed["region"] if parsed.get("region") else "")},
        ))

    # 2. Try CallerID.com basic lookup
    try:
        resp = await client.get(
            "https://www.callerid.com/results/?number=" + re.sub(r'[^\d]', '', phone),
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            # Look for name/location in page
            name_m = re.search(r'<h1[^>]*class="[^"]*name[^"]*"[^>]*>([^<]+)</h1>', html, re.IGNORECASE)
            if name_m:
                name = name_m.group(1).strip()
                if name and name.lower() not in ("unknown", ""):
                    findings.append(Finding(
                        kind="identity", source="phone_deep2",
                        title="CallerID name: " + name,
                        url="https://www.callerid.com/results/?number=" + re.sub(r'[^\d]', '', phone),
                        snippet="CallerID.com: name=" + name,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "value": "callerid_name=" + name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="phone_deep2: no data for: " + phone)
    return ModuleResult(findings=findings)
