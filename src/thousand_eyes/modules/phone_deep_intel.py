"""Deep phone number intelligence arms.

Passive carrier lookup, number type identification, and telecom
metadata — strictly no SMS triggers or verification calls.
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _is_phone(seed: str) -> bool:
    cleaned = re.sub(r"[\s\-\.\(\)]", "", seed)
    return bool(re.match(r"^\+?\d{7,15}$", cleaned))


def _clean_phone(seed: str) -> str:
    return re.sub(r"[\s\-\.\(\)]", "", seed)


async def numverify_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Numverify phone validation (free tier keyless fallback)."""
        if not _is_phone(seed):
            return ModuleResult(skipped="numverify_intel: not a phone number")
        phone = _clean_phone(seed)
        # Try the public REST endpoint (free tier)
        r = await client.get(
            f"https://numverify.com/api/validate?number={phone}&format=1",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("valid"):
            return ModuleResult()
        country = d.get("country_name") or d.get("country_code") or ""
        carrier = d.get("carrier") or ""
        line_type = d.get("line_type") or ""
        location = d.get("location") or ""
        formatted = d.get("international_format") or phone
        url = f"https://numverify.com/phone-number-validation"
        snippet = f"Phone: {formatted} valid"
        if country:
            snippet += f" — {country}"
        if carrier:
            snippet += f" / {carrier}"
        if line_type:
            snippet += f" ({line_type})"
        if location:
            snippet += f" — {location}"
        return ModuleResult(findings=[Finding(
            kind="account", source="numverify_intel",
            title=f"Phone: {formatted}",
            url=url,
            snippet=snippet,
            evidence="carrier_lookup", tier=1,
            data={"class": "phone", "platform": "numverify", "value": phone,
                  "url": url, "carrier": carrier, "line_type": line_type,
                  "country": country, "location": location},
        )])
    except Exception:
        return ModuleResult()

async def phoneinfoga_intel(client: Client, seed: str) -> ModuleResult:
    """PhoneInfoga-style carrier and NANP lookup for US/CA numbers."""
    if not _is_phone(seed):
        return ModuleResult(skipped="phoneinfoga_intel: not a phone number")
    phone = _clean_phone(seed)
    # US/CA specific: use NANP data
    if phone.startswith("+1") or (phone.startswith("1") and len(phone) == 11):
        area = phone[-10:-7]
        # NANP area code data via public API
        r = await client.get(
            f"https://api.eftapp.com/api/v2/areacode/{area}",
            headers={"Accept": "application/json"}
        )
        if r.status_code == 200:
            d = r.json() or {}
            state = d.get("state") or d.get("province") or ""
            region = d.get("region") or d.get("city") or ""
            url = f"https://www.allareacodes.com/{area}"
            snippet = f"US/CA phone {phone}: area code {area}"
            if state:
                snippet += f" — {state}"
            if region:
                snippet += f" / {region}"
            return ModuleResult(findings=[Finding(
                kind="account", source="phoneinfoga_intel",
                title=f"Phone NANP: {phone}",
                url=url,
                snippet=snippet,
                evidence="carrier_lookup", tier=2,
                data={"class": "phone", "platform": "nanp", "value": phone,
                      "url": url, "area_code": area, "state": state},
            )])
    return ModuleResult(skipped="phoneinfoga_intel: not a US/CA number")

async def twilio_carrier_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Public carrier lookup via phone number lookup APIs."""
        if not _is_phone(seed):
            return ModuleResult(skipped="twilio_carrier_intel: not a phone number")
        phone = _clean_phone(seed)
        # Try the free public carrier lookup endpoint
        r = await client.get(
            f"https://lookups.twilio.com/v1/PhoneNumbers/{phone}",
            headers={"Accept": "application/json"}
        )
        if r.status_code == 200:
            d = r.json() or {}
            carrier = d.get("carrier") or {}
            carrier_name = carrier.get("name") or ""
            mobile_country = carrier.get("mobile_country_code") or ""
            mobile_network = carrier.get("mobile_network_code") or ""
            line_type = carrier.get("type") or ""
            url = f"https://www.twilio.com/lookup"
            snippet = f"Carrier lookup: {phone}"
            if carrier_name:
                snippet += f" — {carrier_name}"
            if line_type:
                snippet += f" ({line_type})"
            if mobile_country and mobile_network:
                snippet += f" MCC/MNC={mobile_country}/{mobile_network}"
            return ModuleResult(findings=[Finding(
                kind="account", source="twilio_carrier_intel",
                title=f"Carrier: {phone}",
                url=url,
                snippet=snippet,
                evidence="carrier_lookup", tier=1,
                data={"class": "phone", "platform": "twilio_lookup", "value": phone,
                      "url": url, "carrier": carrier_name, "line_type": line_type},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()

async def phonevalidator_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PhoneValidator.com free number lookup."""
        if not _is_phone(seed):
            return ModuleResult(skipped="phonevalidator_intel: not a phone number")
        phone = _clean_phone(seed)
        r = await client.get(
            f"https://www.phonevalidator.com/index.aspx?PhoneNumber={phone}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        carrier_m = re.search(r'Carrier[:\s]+([A-Za-z\s]+?)(?:<|\n|$)', r.text, re.I)
        state_m = re.search(r'State[:\s]+([A-Za-z\s]+?)(?:<|\n|$)', r.text, re.I)
        type_m = re.search(r'Line Type[:\s]+([A-Za-z\s]+?)(?:<|\n|$)', r.text, re.I)
        if not carrier_m:
            return ModuleResult()
        carrier = carrier_m.group(1).strip()
        url = f"https://www.phonevalidator.com/index.aspx?PhoneNumber={phone}"
        snippet = f"PhoneValidator: {phone} — {carrier}"
        if state_m:
            snippet += f" / {state_m.group(1).strip()}"
        if type_m:
            snippet += f" ({type_m.group(1).strip()})"
        return ModuleResult(findings=[Finding(
            kind="account", source="phonevalidator_intel",
            title=f"PhoneValidator: {phone}",
            url=url,
            snippet=snippet,
            evidence="carrier_lookup", tier=2,
            data={"class": "phone", "platform": "phonevalidator", "value": phone,
                  "url": url, "carrier": carrier},
        )])
    except Exception:
        return ModuleResult()

async def sync_me_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Sync.me phone contact lookup (passive public search)."""
        if not _is_phone(seed):
            return ModuleResult(skipped="sync_me_intel: not a phone number")
        phone = _clean_phone(seed)
        url = f"https://sync.me/{phone}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for name in page
        name_m = re.search(r'<h1[^>]*>([^<]{3,80})</h1>', r.text)
        if not name_m:
            return ModuleResult()
        name = name_m.group(1).strip()
        if not name or name.lower() in ("unknown", "sync.me"):
            return ModuleResult()
        snippet = f"Sync.me contact: {name} ({phone})"
        return ModuleResult(findings=[Finding(
            kind="account", source="sync_me_intel",
            title=f"Sync.me: {phone}",
            url=url,
            snippet=snippet,
            evidence="carrier_lookup", tier=1,
            data={"class": "phone", "platform": "sync_me", "value": phone,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def truecaller_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Truecaller public reverse phone search (name lookup)."""
        if not _is_phone(seed):
            return ModuleResult(skipped="truecaller_intel: not a phone number")
        phone = _clean_phone(seed)
        # Truecaller public search page
        url = f"https://www.truecaller.com/search/in/{phone}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Extract name from JSON data in page
        name_m = re.search(r'"name"\s*:\s*"([^"]{2,80})"', r.text)
        if not name_m:
            return ModuleResult()
        name = name_m.group(1).strip()
        if name.lower() in ("truecaller", "unknown", ""):
            return ModuleResult()
        snippet = f"Truecaller: {phone} — {name}"
        return ModuleResult(findings=[Finding(
            kind="account", source="truecaller_intel",
            title=f"Truecaller: {phone}",
            url=url,
            snippet=snippet,
            evidence="carrier_lookup", tier=1,
            data={"class": "phone", "platform": "truecaller", "value": phone,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

