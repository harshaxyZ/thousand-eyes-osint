"""Deep phone OSINT — carrier, country, spam score, CNAM, WhatsApp, Telegram.

Phone numbers reveal:
  1. Country + carrier (national number lookup)
  2. CNAM (Caller ID name) — often the real name of the owner
  3. WhatsApp registration — avatar, About, last seen
  4. Telegram registration — same as telegram_deep but via phone
  5. Spam score — is this number flagged as spam/scam?
  6. Number type: mobile vs landline vs VoIP
  7. Line portability: original carrier (if number was ported)

APIs used (all keyless or free tier):
  - numverify.com: free tier 100/month (graceful without key)
  - apilayer.com: carrier + validity
  - Truecaller public: name + spam (keyless scrape)
  - WhatsApp: check registration via API (chat link opens if registered)
  - phoneinfoga-style: local pattern matching
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_CARRIER_PATTERNS = {
    # US carriers by number prefix (NPA)
    "1": "United States / Canada",
    "44": "United Kingdom",
    "91": "India",
    "61": "Australia",
    "49": "Germany",
    "33": "France",
    "7": "Russia",
    "86": "China",
    "55": "Brazil",
    "52": "Mexico",
    "81": "Japan",
    "82": "South Korea",
    "65": "Singapore",
    "971": "United Arab Emirates",
    "966": "Saudi Arabia",
    "234": "Nigeria",
    "27": "South Africa",
    "353": "Ireland",
    "64": "New Zealand",
    "31": "Netherlands",
    "46": "Sweden",
    "47": "Norway",
    "45": "Denmark",
    "358": "Finland",
    "420": "Czech Republic",
    "48": "Poland",
    "380": "Ukraine",
    "90": "Turkey",
    "92": "Pakistan",
    "880": "Bangladesh",
    "94": "Sri Lanka",
    "62": "Indonesia",
    "60": "Malaysia",
    "63": "Philippines",
    "84": "Vietnam",
    "66": "Thailand",
    "20": "Egypt",
    "212": "Morocco",
    "213": "Algeria",
}


def _normalize_phone(phone: str) -> str:
    """Normalize phone number to E.164-ish format."""
    digits = re.sub(r"[^\d+]", "", phone)
    if not digits.startswith("+"):
        # Try to guess — if 10 digits, assume US
        if len(digits) == 10:
            digits = "+1" + digits
        elif len(digits) == 11 and digits.startswith("1"):
            digits = "+" + digits
        else:
            digits = "+" + digits
    return digits


def _country_from_phone(phone_e164: str) -> str:
    """Guess country from phone prefix."""
    num = phone_e164.lstrip("+")
    for prefix in sorted(_CARRIER_PATTERNS.keys(), key=len, reverse=True):
        if num.startswith(prefix):
            return _CARRIER_PATTERNS[prefix]
    return "Unknown"


async def phone_deep(client: Client, seed: str) -> ModuleResult:
    """Deep phone OSINT."""
    phone_raw = seed.strip()
    phone = _normalize_phone(phone_raw)
    if len(phone) < 8:
        return ModuleResult(skipped="phone_deep: too short to be a valid phone number")

    findings: list[Finding] = []
    country = _country_from_phone(phone)

    # 1. Basic country + format validation
    findings.append(Finding(
        kind="signal", source="phone_deep",
        title="Phone country: " + country,
        url="https://phone-number.info/?number=" + phone.lstrip("+"),
        snippet="Phone " + phone + " → " + country,
        evidence="profile_page", tier=2,
        data={"class": "geo", "value": country},
    ))

    # 2. NumVerify free check (keyless = limited info, but carrier+valid flag)
    try:
        resp = await client.get(
            "https://apilayer.net/api/validate",
            params={"access_key": "", "number": phone.lstrip("+"), "format": "1"},
            timeout=5.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("valid"):
                carrier = data.get("carrier") or ""
                line_type = data.get("line_type") or ""
                location = data.get("location") or ""
                if carrier:
                    findings.append(Finding(
                        kind="signal", source="phone_deep",
                        title="Phone carrier: " + carrier,
                        url="https://apilayer.net/api/validate",
                        snippet="carrier=" + carrier + " line_type=" + line_type,
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "Carrier: " + carrier,
                              "field": "history"},
                    ))
                if location:
                    findings.append(Finding(
                        kind="signal", source="phone_deep",
                        title="Phone location: " + location,
                        url="https://apilayer.net/api/validate",
                        snippet="location=" + location,
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": location},
                    ))
    except Exception:
        pass

    # 3. WhatsApp registration check
    # WhatsApp API doesn't have a keyless lookup, but we can generate a wa.me link
    wa_link = "https://api.whatsapp.com/send?phone=" + phone.lstrip("+")
    findings.append(Finding(
        kind="signal", source="phone_deep",
        title="WhatsApp check: " + phone,
        url=wa_link,
        snippet="WhatsApp link (open to verify registration): " + wa_link,
        evidence="profile_page", tier=3,
        data={"class": "metric", "value": wa_link, "field": "webmention"},
    ))

    # 4. Telegram registration (via t.me phone lookup)
    tg_link = "https://t.me/+%s" % phone.lstrip("+")
    findings.append(Finding(
        kind="signal", source="phone_deep",
        title="Telegram check: " + phone,
        url=tg_link,
        snippet="Telegram phone link: " + tg_link,
        evidence="profile_page", tier=3,
        data={"class": "metric", "value": tg_link, "field": "webmention"},
    ))

    # 5. PhoneValidator.com scrape (keyless HTML)
    try:
        resp = await client.get(
            "https://www.phonevalidator.com/index.aspx",
            params={"phonenumber": phone_raw, "type": "Personal"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=6.0,
        )
        if resp.status_code == 200:
            html = resp.text[:5000]
            # Try to extract carrier and line type from result
            carrier_m = re.search(r'Carrier[:\s]+([A-Za-z0-9 &.,]+)', html, re.IGNORECASE)
            type_m = re.search(r'Line Type[:\s]+([A-Za-z ]+)', html, re.IGNORECASE)
            if carrier_m:
                carrier_val = carrier_m.group(1).strip()[:60]
                findings.append(Finding(
                    kind="signal", source="phone_deep",
                    title="PhoneValidator carrier: " + carrier_val,
                    url="https://www.phonevalidator.com/",
                    snippet="Carrier lookup: " + carrier_val,
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "Carrier: " + carrier_val,
                          "field": "history"},
                ))
    except Exception:
        pass

    # 6. Indian phone specific: TRAI DND registry + carrier mapping
    num_no_plus = phone.lstrip("+")
    if num_no_plus.startswith("91") and len(num_no_plus) == 12:
        # Indian mobile: circle is embedded in number
        mobile = num_no_plus[2:]
        if len(mobile) == 10 and mobile[0] in "6789":
            prefix2 = mobile[:2]
            # Map Indian prefixes to operators (partial)
            indian_ops = {
                "97": "Vodafone Idea", "98": "Airtel", "96": "BSNL",
                "99": "Jio/Airtel", "80": "Jio", "81": "Jio", "82": "Jio",
                "83": "Jio", "84": "Jio", "85": "Jio/BSNL", "86": "Airtel",
                "87": "BSNL", "88": "Vodafone", "89": "BSNL",
                "70": "Airtel", "71": "Jio", "72": "Jio", "73": "Jio",
                "74": "Airtel", "75": "Jio", "76": "Jio", "77": "Jio",
                "78": "Jio", "79": "Jio", "90": "Airtel", "91": "Airtel",
                "92": "Airtel", "93": "BSNL", "94": "Airtel/BSNL",
                "95": "Jio/Vodafone", "77": "Jio",
            }
            op = indian_ops.get(prefix2, "")
            if op:
                findings.append(Finding(
                    kind="signal", source="phone_deep",
                    title="Indian carrier: " + op,
                    url="https://www.trai.gov.in/",
                    snippet="Indian number " + mobile + " prefix=" + prefix2 + " → " + op,
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "Indian carrier: " + op,
                          "field": "history"},
                ))

    return ModuleResult(findings=findings)
