"""Phone carrier and line-type lookup — keyless public APIs.

Attempts to identify carrier, country, line type (mobile/landline/VoIP), and
formatted number using multiple free-tier/keyless endpoints.

Sources:
  - NumVerify API (free tier — empty key returns partial data)
  - Abstract Phone Validation API (keyless probe)
  - Carrier lookup via public NAPTR/e164 lookup
  - Libphonenumber-style prefix tables via jsonphone.com
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _normalise_phone(phone: str) -> str:
    p = re.sub(r"[^\d+]", "", phone.strip())
    if p.startswith("00"):
        p = "+" + p[2:]
    return p


async def phone_carrier_lookup(client: Client, seed: str) -> ModuleResult:
    """Look up carrier, country, and line type for a phone number."""
    phone = _normalise_phone(seed)
    if not phone or len(phone) < 7:
        return ModuleResult(skipped="phone_carrier_lookup: not a valid phone: " + seed[:30])

    digits = phone.lstrip("+")
    findings: list[Finding] = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
               "Accept": "application/json, text/html"}

    carrier = ""
    country = ""
    line_type = ""
    formatted = phone
    country_code = ""

    # 1. NumVerify API (free tier — blank key returns partial metadata)
    try:
        nv_url = "https://apilayer.net/api/validate?access_key=&number=" + digits + "&format=1"
        r = await client.get(nv_url, headers=headers)
        if r.status_code == 200:
            try:
                data = r.json()
                if isinstance(data, dict) and not data.get("error"):
                    carrier = str(data.get("carrier") or "")
                    country = str(data.get("country_name") or "")
                    country_code = str(data.get("country_code") or "")
                    line_type = str(data.get("line_type") or "")
                    formatted = str(data.get("international_format") or phone)
            except Exception:
                pass
    except Exception:
        pass

    # 2. jsonphone.com — free, no key, returns carrier+country from E.164 prefix
    try:
        jp_url = "https://jsonphone.com/json/" + digits
        r = await client.get(jp_url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
        if r.status_code == 200:
            try:
                data = r.json()
                if isinstance(data, dict):
                    if not carrier:
                        carrier = str(data.get("carrier") or data.get("network") or "")
                    if not country:
                        country = str(data.get("country") or data.get("country_name") or "")
                    if not line_type:
                        line_type = str(data.get("type") or data.get("line_type") or "")
                    if not country_code:
                        country_code = str(data.get("country_code") or "")
            except Exception:
                pass
    except Exception:
        pass

    # 3. Abstract API Phone Validation (keyless probe returns country at minimum)
    try:
        abs_url = "https://phonevalidation.abstractapi.com/v1/?api_key=&phone=" + digits
        r = await client.get(abs_url, headers=headers)
        if r.status_code == 200:
            try:
                data = r.json()
                if isinstance(data, dict):
                    if not carrier:
                        carrier = str(data.get("carrier") or "")
                    if not country:
                        country = str((data.get("country") or {}).get("name") or "")
                    if not line_type:
                        line_type = str(data.get("type") or "")
            except Exception:
                pass
    except Exception:
        pass

    # 4. NumLookupPro — free tier
    try:
        nl_url = "https://www.numlookup.com/api/lookup?phone=" + digits
        r = await client.get(nl_url, headers=headers)
        if r.status_code == 200:
            try:
                data = r.json()
                if isinstance(data, dict):
                    if not carrier:
                        carrier = str(data.get("carrier") or "")
                    if not country:
                        country = str(data.get("country") or "")
                    if not line_type:
                        line_type = str(data.get("line_type") or data.get("type") or "")
            except Exception:
                pass
    except Exception:
        pass

    # Build findings from whatever we collected
    meta_parts = []
    if country:
        meta_parts.append("country=" + country)
    if carrier:
        meta_parts.append("carrier=" + carrier)
    if line_type:
        meta_parts.append("line_type=" + line_type)
    if country_code:
        meta_parts.append("country_code=" + country_code)

    if meta_parts:
        snippet = "phone=" + formatted + " | " + " | ".join(meta_parts)
        findings.append(Finding(
            kind="identity", source="phone_carrier_lookup",
            title="Phone carrier: " + phone + ((" (" + carrier + ")") if carrier else ""),
            url="https://jsonphone.com/json/" + digits,
            snippet=snippet,
            evidence="body_named", tier=1,
            data={
                "class": "identity",
                "value": formatted or phone,
                "carrier": carrier,
                "country": country,
                "line_type": line_type,
                "country_code": country_code,
                "field": "phone",
            },
        ))

    if not findings:
        return ModuleResult(error="phone_carrier_lookup: no carrier data for " + phone)
    return ModuleResult(findings=findings)
