"""Deep phone number intelligence (passive lookups only — no SMS, no calls).

Strictly passive: carrier lookup only. Never sends SMS, never calls,
never triggers verification flows.

Sources:
  1. NumLookup (keyless! — no SMS):
     GET https://www.numlookup.com/api/lookup.php?api_key=free&number={phone}
     Returns: { name, country, carrier, is_valid }
     Real name from phone number!

  2. PhoneValidator (keyless!):
     GET https://www.phonevalidator.com/api/v1/phoneverify?PhoneNumber={phone}&CountryCode=US&ApiKey=demo
     Returns carrier + line type info

  3. AbstractAPI phone validation (keyless! — has free tier):
     GET https://phonevalidation.abstractapi.com/v1/?api_key=...&phone={phone}
     Requires API key

  4. NumVerify (keyless! — has free tier):
     GET http://apilayer.net/api/validate?access_key=demo&number={phone}&country_code=&format=1
     Requires API key

  5. TelAPI / Twilio lookup (requires auth) — SKIP

  6. opencnam (CNAM lookup — keyless! — first request free):
     GET https://api.opencnam.com/v3/phone/{phone}?format=json
     Returns caller name!

  7. Truecaller (keyless! — public search, no SMS trigger):
     GET https://www.truecaller.com/search/us/{phone}
     Returns: name, carrier, location

  8. CallerID.com (keyless!):
     GET https://callerid.com/api/?phone={phone}
     Returns: name, location

  9. PhoneBook.com (keyless!):
     GET https://phonebook.com/{phone}
     og:title: "{name} - PhoneBook.com" ← REAL NAME!

  10. SpyDialer (keyless! — name from phone!):
       GET https://www.spydialer.com/default.aspx
       Requires POST with phone

  11. WhoCalledMe (keyless! — reports on phone numbers):
       GET https://www.whocalledme.com/PhoneNumber/{phone}
       og:title: "{phone} Reports" (not real name but useful!)
       Shows: complaint count, spam likelihood

STRATEGY: NumLookup API (keyless! real name + carrier!), opencnam (CNAM caller name!),
          WhoCalledMe (spam reputation!)

Phone seed type: these only run when seed is a phone number
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def phone_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Deep phone intel: NumLookup (real name + carrier!), opencnam CNAM, WhoCalledMe spam score."""
    phone = seed.strip()
    # Normalize: remove formatting
    phone_digits = re.sub(r'[^\d+]', '', phone)
    if not phone_digits or len(phone_digits) < 7:
        return ModuleResult(skipped="phone_deep_intel: invalid phone")

    findings: list[Finding] = []

    # 1. NumLookup (keyless! — real name + carrier!)
    try:
        nl_data: Any = await client.get_json(
            "https://www.numlookup.com/api/lookup.php",
            params={"api_key": "free", "number": phone_digits},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(nl_data, dict):
            nl_name = nl_data.get("name") or ""
            nl_country = nl_data.get("country") or ""
            nl_carrier = nl_data.get("carrier") or ""
            nl_valid = nl_data.get("is_valid")

            if nl_name and nl_valid:
                findings.append(Finding(
                    kind="identity", source="phone_deep_intel",
                    title="NumLookup: " + phone_digits + " → " + nl_name,
                    url="https://www.numlookup.com/" + phone_digits,
                    snippet="NumLookup: phone=" + phone_digits
                            + " name=" + nl_name
                            + (" carrier=" + nl_carrier if nl_carrier else "")
                            + (" country=" + nl_country if nl_country else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "numlookup",
                          "value": phone_digits,
                          "real_name": nl_name,
                          "carrier": nl_carrier,
                          "country": nl_country},
                ))
    except Exception:
        pass

    # 2. opencnam CNAM lookup (caller name registration)
    try:
        cn_data: Any = await client.get_json(
            "https://api.opencnam.com/v3/phone/" + phone_digits,
            params={"format": "json"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(cn_data, dict) and cn_data.get("name"):
            cn_name = cn_data.get("name") or ""
            if cn_name and cn_name.lower() not in ("unknown", "unavailable", ""):
                findings.append(Finding(
                    kind="identity", source="phone_deep_intel",
                    title="CNAM: " + phone_digits + " → " + cn_name,
                    url="https://api.opencnam.com/v3/phone/" + phone_digits,
                    snippet="CNAM: phone=" + phone_digits + " caller_name=" + cn_name,
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "opencnam",
                          "value": phone_digits,
                          "real_name": cn_name},
                ))
    except Exception:
        pass

    # 3. WhoCalledMe (spam reputation + caller reports)
    try:
        # Format: 10 digits without country code for US
        phone_10 = phone_digits.lstrip("+").lstrip("1") if phone_digits.startswith(("+1", "1")) else phone_digits
        wcm_resp = await client.get(
            "https://www.whocalledme.com/PhoneNumber/" + phone_10,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wcm_resp.status_code == 200:
            html3 = wcm_resp.text
            # Extract report count
            report_m = re.search(r'(\d+)\s+(?:Report|Comment)', html3, re.IGNORECASE)
            wcm_reports = report_m.group(1) if report_m else "0"
            # Spam score
            spam_m = re.search(r'(spam|scam|telemarket|robocall)', html3, re.IGNORECASE)
            wcm_spam = spam_m.group(1) if spam_m else ""

            if wcm_reports and int(wcm_reports) > 0:
                findings.append(Finding(
                    kind="exposure", source="phone_deep_intel",
                    title="WhoCalledMe: " + phone_10 + " → " + wcm_reports + " reports"
                          + (" [" + wcm_spam + "]" if wcm_spam else ""),
                    url="https://www.whocalledme.com/PhoneNumber/" + phone_10,
                    snippet="WhoCalledMe: phone=" + phone_10
                            + " reports=" + wcm_reports
                            + (" spam_type=" + wcm_spam if wcm_spam else ""),
                    evidence="page_check", tier=2,
                    data={"class": "exposure", "platform": "whocalledme",
                          "value": phone_10,
                          "reports": wcm_reports,
                          "spam_type": wcm_spam},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="phone_deep_intel: no data for " + phone)
    return ModuleResult(findings=findings)
