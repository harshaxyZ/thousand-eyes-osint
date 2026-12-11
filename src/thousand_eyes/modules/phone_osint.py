"""Phone number OSINT — extended lookups beyond phonenumbers library.

phone_arm.py handles the phonenumbers metadata (carrier/geo/timezone from range).
This module adds:
  - Truecaller public search: registered display name
  - NumLookupAPI: live carrier and line-type lookup (free, no auth)

No login probes. No SMS sending. All passive.
"""

from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult


def _normalise(phone: str) -> str:
    """Normalise to E.164 format, e.g. +919876543210"""
    digits = re.sub(r"[^\d+]", "", phone)
    if not digits.startswith("+"):
        if len(digits) == 10 and digits[0] in "6789":
            return "+91" + digits
        if len(digits) == 10:
            return "+1" + digits
    return digits


async def truecaller_lookup(client: Client, seed: str) -> ModuleResult:
    """Passive Truecaller public search for registered name.

    Truecaller has a public search at truecaller.com/search/ — returns
    the name registered to the number if the account is public.
    No auth needed; heavily rate-limited so we try once and move on.
    """
    if not seed or seed.strip() == "+":
        return ModuleResult(skipped="truecaller: no phone")

    phone = _normalise(seed.strip())
    if len(phone) < 8:
        return ModuleResult(skipped="truecaller: too short")

    # Public search URL (no login)
    url = "https://www.truecaller.com/search/in/" + quote(phone.lstrip("+"))
    try:
        resp = await client.get(url, timeout=12.0, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
    except Exception as exc:
        return ModuleResult(error="truecaller: " + describe(exc))

    if resp.status_code not in (200, 302):
        return ModuleResult()

    body = resp.text
    findings = []

    # Extract name from og:title or JSON-LD
    name_m = re.search(r'"name"\s*:\s*"([^"]{2,60})"', body)
    if name_m:
        name = name_m.group(1)
        if name and name.lower() not in ("truecaller", "caller id"):
            findings.append(Finding(
                kind="identity", source="truecaller",
                title="Truecaller name: " + name,
                url=url, snippet="truecaller registered name: " + name,
                evidence="body_named", tier=1,
                data={"class": "name", "value": name}
            ))

    return ModuleResult(findings=findings)
