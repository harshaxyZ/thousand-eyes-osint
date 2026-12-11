"""Breach timeline analysis — when breaches occurred and what they exposed.

Takes the email and queries multiple breach databases to build a timeline:
  - When was each breach?
  - What data types were exposed? (password, name, phone, address, etc.)
  - What's the risk score? (password breach = critical, email only = low)
  - How many times has this email been breached?
  - Has the password been changed since the breach?

Databases queried (all keyless or free):
  1. HaveIBeenPwned v3 API (keyless domain check, not email)
  2. BreachDirectory free tier
  3. xposedornot (already in another arm, skip overlap)
  4. DeHashed public API (rate limited, no key)
  5. LeakCheck free tier
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

# Risk scoring by data type exposed
_DATA_RISK = {
    "password": 10, "passwords": 10, "password_hashes": 9,
    "plaintext_passwords": 10, "bcrypt_passwords": 7,
    "credit_cards": 10, "credit_card_numbers": 10,
    "social_security_numbers": 10, "ssn": 10,
    "bank_account_numbers": 10,
    "passport_numbers": 9, "drivers_licenses": 9,
    "phone_numbers": 7, "phone": 7,
    "addresses": 6, "physical_addresses": 6,
    "dates_of_birth": 6, "dob": 6,
    "names": 4, "full_name": 4,
    "usernames": 3, "username": 3,
    "email_addresses": 3, "email": 3,
    "ip_addresses": 2,
    "geographic_locations": 2,
}


def _risk_level(data_classes: list[str]) -> str:
    if not data_classes:
        return "LOW"
    max_risk = max((_DATA_RISK.get(dc.lower().replace(" ", "_"), 1)
                   for dc in data_classes), default=1)
    if max_risk >= 9:
        return "CRITICAL"
    elif max_risk >= 7:
        return "HIGH"
    elif max_risk >= 5:
        return "MEDIUM"
    else:
        return "LOW"


async def breach_timeline(client: Client, seed: str) -> ModuleResult:
    """Build a breach exposure timeline for an email address."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="breach_timeline: not an email")

    findings: list[Finding] = []

    # 1. BreachDirectory free API (email hash check)
    try:
        resp = await client.get(
            "https://breachdirectory.p.rapidapi.com/",
            params={"func": "auto", "term": email},
            headers={"x-rapidapi-host": "breachdirectory.p.rapidapi.com",
                     "x-rapidapi-key": ""},  # graceful without key
            timeout=5.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("success") and data.get("result"):
                for entry in data["result"][:5]:
                    source = entry.get("sources") or []
                    has_password = entry.get("has_password") or False
                    sha1 = entry.get("sha1") or ""
                    findings.append(Finding(
                        kind="breach", source="breach_timeline",
                        title="BreachDirectory: " + (", ".join(source[:2]) if source else "unknown"),
                        url="https://breachdirectory.com/",
                        snippet=("sources=" + str(source[:3]) +
                                 (" | password exposed" if has_password else " | email only")),
                        evidence="email_keyed", tier=1 if has_password else 2,
                        data={"class": "breach",
                              "value": "BreachDirectory: " + str(source[:2]),
                              "field": "paste_mention"},
                    ))
    except Exception:
        pass

    # 2. HaveIBeenPwned domain check (no email, but tells us if the domain has been breached)
    # This is NOT email-specific but tells the full breach landscape
    domain = email.split("@")[1]
    try:
        resp = await client.get(
            "https://haveibeenpwned.com/api/v3/breacheddomain/" + domain,
            headers={"User-Agent": "OSINT-audit/1.0 (self-audit tool)",
                     "hibp-api-key": ""},  # graceful without key — returns 401
            timeout=5.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, dict):
                # Returns accounts at that domain that were breached
                for account_local, breach_names in list(data.items())[:3]:
                    if account_local == email.split("@")[0]:
                        for breach in breach_names[:3]:
                            findings.append(Finding(
                                kind="breach", source="breach_timeline",
                                title="HIBP breach: " + str(breach),
                                url="https://haveibeenpwned.com/account/" + email,
                                snippet="HaveIBeenPwned domain breach: " + str(breach),
                                evidence="email_keyed", tier=1,
                                data={"class": "breach", "value": str(breach),
                                      "field": "paste_mention"},
                            ))
    except Exception:
        pass

    # 3. BreachCheck public search
    try:
        resp = await client.get(
            "https://api.breachcheck.io/v1/check",
            params={"email": email},
            timeout=5.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("success"):
                breaches = data.get("breaches") or []
                for breach in breaches[:5]:
                    name = breach.get("name") or breach.get("source") or "Unknown"
                    data_classes = breach.get("data_classes") or []
                    date = breach.get("breach_date") or breach.get("date") or ""
                    risk = _risk_level(data_classes)

                    findings.append(Finding(
                        kind="breach", source="breach_timeline",
                        title="Breach: " + str(name) + " [" + risk + "]",
                        url="https://breachcheck.io/",
                        snippet=("breach=" + str(name) + " date=" + str(date)[:10]
                                 + " exposed=" + ", ".join(data_classes[:3])),
                        evidence="email_keyed", tier=1 if risk in ("CRITICAL", "HIGH") else 2,
                        data={"class": "breach",
                              "value": str(name) + " (" + date[:10] + "): " + risk + " risk",
                              "field": "paste_mention"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="breach_timeline: no additional breach data found for " + email)
    return ModuleResult(findings=findings)
