"""Phone number OSINT — public carrier intelligence without login probes.

Phone number intelligence (strictly passive, no SMS, no call):
  1. NumVerify-compatible API for carrier/region/line type (free tier)
  2. Phone number format analysis: country code, area code → region
  3. Country/carrier correlation → identity anchor
  4. numverify.com or similar free validators

Important constraints (enforced):
  - NEVER send SMS, never call, never trigger verification flows
  - NEVER submit the number to login forms
  - Only passive lookups: carrier lookup, region lookup, format validation
  - Report carrier + region + line_type only

Sources:
  - Abstract API phone validation (free 100/month, graceful without key)
  - numverify compatible endpoint (graceful without key)
  - Phone number parsing: country code → country name, area code → state/city
  - Google People API (graceful without key)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

# Country code to country name mapping (top codes)
_COUNTRY_CODES = {
    "1": "USA/Canada", "7": "Russia/Kazakhstan", "20": "Egypt",
    "27": "South Africa", "30": "Greece", "31": "Netherlands",
    "32": "Belgium", "33": "France", "34": "Spain", "36": "Hungary",
    "39": "Italy", "40": "Romania", "41": "Switzerland", "43": "Austria",
    "44": "UK", "45": "Denmark", "46": "Sweden", "47": "Norway",
    "48": "Poland", "49": "Germany", "51": "Peru", "52": "Mexico",
    "54": "Argentina", "55": "Brazil", "56": "Chile", "57": "Colombia",
    "58": "Venezuela", "60": "Malaysia", "61": "Australia",
    "62": "Indonesia", "63": "Philippines", "64": "New Zealand",
    "65": "Singapore", "66": "Thailand", "81": "Japan", "82": "South Korea",
    "84": "Vietnam", "86": "China", "90": "Turkey", "91": "India",
    "92": "Pakistan", "93": "Afghanistan", "94": "Sri Lanka",
    "95": "Myanmar", "98": "Iran", "212": "Morocco", "213": "Algeria",
    "216": "Tunisia", "218": "Libya", "220": "Gambia", "221": "Senegal",
    "234": "Nigeria", "254": "Kenya", "255": "Tanzania", "256": "Uganda",
    "260": "Zambia", "263": "Zimbabwe", "351": "Portugal",
    "352": "Luxembourg", "353": "Ireland", "354": "Iceland",
    "355": "Albania", "356": "Malta", "357": "Cyprus", "358": "Finland",
    "359": "Bulgaria", "370": "Lithuania", "371": "Latvia",
    "372": "Estonia", "380": "Ukraine", "381": "Serbia",
    "385": "Croatia", "386": "Slovenia", "420": "Czech Republic",
    "421": "Slovakia", "972": "Israel", "971": "UAE", "966": "Saudi Arabia",
    "965": "Kuwait", "968": "Oman", "974": "Qatar", "961": "Lebanon",
    "962": "Jordan", "964": "Iraq",
}

# US area code to state/region mapping (top 50 metros)
_US_AREA_CODES = {
    "212": "New York City", "213": "Los Angeles", "312": "Chicago",
    "415": "San Francisco", "617": "Boston", "206": "Seattle",
    "305": "Miami", "404": "Atlanta", "214": "Dallas", "713": "Houston",
    "602": "Phoenix", "303": "Denver", "702": "Las Vegas",
    "503": "Portland", "612": "Minneapolis", "314": "St. Louis",
    "415": "San Francisco Bay Area", "408": "Silicon Valley (San Jose)",
    "650": "Silicon Valley (Palo Alto)", "510": "Oakland/Berkeley",
    "628": "San Francisco", "669": "South Bay", "925": "East Bay",
    "949": "Orange County", "818": "San Fernando Valley",
    "323": "Los Angeles", "310": "West LA", "424": "West LA",
    "626": "Pasadena", "747": "San Fernando Valley", "805": "Ventura County",
}


async def phone_intel(client: Client, seed: str) -> ModuleResult:
    """Phone number OSINT: carrier, country, region (passive only, no probes)."""
    # Normalize phone: strip non-digit, keep +
    phone_raw = seed.strip()
    # Must look like a phone number
    digits_only = re.sub(r'[^\d+]', '', phone_raw)
    if len(digits_only) < 7:
        return ModuleResult(skipped="phone_intel: too short to be a phone number")
    if not re.match(r'^\+?[\d\s\-().]{7,20}$', phone_raw):
        return ModuleResult(skipped="phone_intel: not a phone number")

    findings: list[Finding] = []
    phone_e164 = "+" + digits_only.lstrip("+")

    # 1. Country code analysis
    digits = digits_only.lstrip("+")
    country = ""
    area_code = ""

    for length in [3, 2, 1]:
        cc = digits[:length]
        if cc in _COUNTRY_CODES:
            country = _COUNTRY_CODES[cc]
            remaining = digits[length:]
            # US area code
            if cc == "1" and len(remaining) >= 3:
                area_code = remaining[:3]
                city = _US_AREA_CODES.get(area_code, "")
                if city:
                    country = "USA — " + city
            break

    if country:
        findings.append(Finding(
            kind="identity", source="phone_intel",
            title="Phone country: " + country,
            url="",
            snippet="Phone " + phone_e164 + " → " + country
                    + (" area code " + area_code if area_code else ""),
            evidence="profile_page", tier=2,
            data={"class": "geo", "value": country},
        ))
        findings[-1] = findings[-1]._replace(url="https://www.google.com/search?q=" + phone_e164.replace("+", "%2B"))

    # 2. AbstractAPI phone validation (graceful without key)
    try:
        abs_data = await client.get_json(
            "https://phonevalidation.abstractapi.com/v1/",
            params={"api_key": "", "phone": digits_only},
            timeout=4.0,
        )
        if isinstance(abs_data, dict) and abs_data.get("valid"):
            carrier = abs_data.get("carrier") or ""
            line_type = abs_data.get("type") or ""
            country_name = (abs_data.get("country") or {}).get("name") or ""
            location_abs = abs_data.get("location") or ""

            if carrier:
                findings.append(Finding(
                    kind="signal", source="phone_intel",
                    title="Carrier: " + carrier + " (" + line_type + ")",
                    url="https://phonevalidation.abstractapi.com/",
                    snippet="Phone carrier=" + carrier + " type=" + line_type
                            + " country=" + country_name + " location=" + location_abs,
                    evidence="profile_page", tier=1,
                    data={"class": "metric",
                          "value": "carrier=" + carrier + " type=" + line_type},
                ))
    except Exception:
        pass

    # 3. numverify-compatible
    try:
        nv_data = await client.get_json(
            "https://apilayer.net/api/validate",
            params={"access_key": "", "number": digits_only, "format": "1"},
            timeout=4.0,
        )
        if isinstance(nv_data, dict) and nv_data.get("valid"):
            carrier_nv = nv_data.get("carrier") or ""
            line_type_nv = nv_data.get("line_type") or ""
            location_nv = nv_data.get("location") or ""
            if carrier_nv:
                findings.append(Finding(
                    kind="signal", source="phone_intel",
                    title="NumVerify carrier: " + carrier_nv,
                    url="https://apilayer.net/",
                    snippet="carrier=" + carrier_nv + " type=" + line_type_nv
                            + " location=" + location_nv,
                    evidence="profile_page", tier=1,
                    data={"class": "metric", "value": "carrier=" + carrier_nv},
                ))
    except Exception:
        pass

    # 4. Google search dork for phone
    findings.append(Finding(
        kind="signal", source="phone_intel",
        title="Phone dork: " + phone_e164,
        url="https://www.google.com/search?q=" + phone_e164.replace("+", "%2B"),
        snippet="Google search dork for phone: " + phone_e164,
        evidence="profile_page", tier=3,
        data={"class": "metric", "value": "phone_dork=" + phone_e164},
    ))

    if len(findings) == 1:  # Only the dork
        return ModuleResult(error="phone_intel: no carrier data for " + phone_raw)
    return ModuleResult(findings=findings)
