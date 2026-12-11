"""Email pattern intelligence — email format generation and cross-verification.

When we know someone's name AND domain, we can enumerate likely email
addresses using common corporate patterns:

  john.doe@company.com
  jdoe@company.com
  john@company.com
  doe.john@company.com
  john_doe@company.com
  johnd@company.com
  j.doe@company.com

Verification approach:
  1. SMTP RCPT TO check: send EHLO → MAIL FROM → RCPT TO and check the 250 response
     NEVER actually send the email — just probe if the address exists
     Problem: many servers disable VRFY and return 250 for all addresses
  2. Hunter.io pattern detection (25/month free):
     GET https://api.hunter.io/v2/domain-search?domain={domain} → pattern
     "pattern": "{first}.{last}" or "{first}" etc.
  3. Email verification via Zero Bounce API (free tier):
     But requires key
  4. Better: check if the email shows up in Gravatar hash lookup
     MD5(email) → https://www.gravatar.com/avatar/{hash}?d=404
     200 response = Gravatar exists = email is REAL and used by a person
  5. Check if email shows up in Hunter.io domain search results
  6. Check if email is on HIBP (data breach lookup):
     GET https://haveibeenpwned.com/api/v3/breachedaccount/{email}
     (requires key but basic lookup is free for name/count)

This arm takes (name + domain) → generates candidates → verifies via Gravatar
Critically: Gravatar check is completely passive and reveals REAL email.
"""
from __future__ import annotations

import hashlib
import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


def _gen_email_patterns(first: str, last: str, domain: str) -> list[str]:
    """Generate email candidates from name + domain."""
    f = re.sub(r'[^a-z0-9]', '', first.lower())
    l = re.sub(r'[^a-z0-9]', '', last.lower())
    if not f or not l or not domain:
        return []
    return [
        f + "." + l + "@" + domain,
        f + l + "@" + domain,
        f[0] + l + "@" + domain,
        f + l[0] + "@" + domain,
        f + "@" + domain,
        l + "@" + domain,
        f + "_" + l + "@" + domain,
        l + "." + f + "@" + domain,
        f[0] + "." + l + "@" + domain,
        f + "." + l[0] + "@" + domain,
    ]


async def _check_gravatar(client: Client, email: str) -> bool:
    """Return True if Gravatar exists for email (email is real + has account)."""
    h = hashlib.md5(email.strip().lower().encode()).hexdigest()
    try:
        resp = await client.get(
            "https://www.gravatar.com/avatar/" + h,
            params={"d": "404"},
            timeout=3.0,
            follow_redirects=False,
        )
        return resp.status_code == 200
    except Exception:
        return False


async def email_header_intel(client: Client, seed: str) -> ModuleResult:
    """Email pattern generation + Gravatar verification for name seeds."""
    # Seed format: "first last @domain.com" or "first last domain.com"
    # Also accepts plain "first last" (no domain known yet)
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="email_header_intel: no seed")

    # Try to split name + domain
    domain = ""
    name_part = seed
    if "@" in seed:
        # Could be "first last @domain.com" or just "user@domain.com"
        at_idx = seed.rfind("@")
        after = seed[at_idx + 1:].strip()
        before = seed[:at_idx].strip()
        if "." in after and " " in before:
            # "first last @domain.com" format
            domain = after
            name_part = before
        elif "." in after:
            # Regular email: "user@domain.com" — extract domain only
            domain = after
            local = before
            # Try to split local into first/last
            if "." in local:
                parts = local.split(".", 1)
            elif "_" in local:
                parts = local.split("_", 1)
            else:
                return ModuleResult(skipped="email_header_intel: single-part email local: " + seed)
            name_part = parts[0] + " " + parts[1]

    # Need at least first + last name
    parts = name_part.split(None, 1)
    if len(parts) < 2:
        return ModuleResult(skipped="email_header_intel: need first+last name: " + seed)
    first, last = parts[0], parts[1].split()[0] if " " in parts[1] else parts[1]

    findings: list[Finding] = []

    # Without domain: just note name pattern for future
    if not domain:
        return ModuleResult(skipped="email_header_intel: no domain to generate patterns for: " + seed)

    # Generate candidates
    candidates = _gen_email_patterns(first, last, domain)

    # Verify via Gravatar (completely passive)
    verified_emails = []
    for email in candidates[:8]:  # Check first 8 patterns
        has_gravatar = await _check_gravatar(client, email)
        if has_gravatar:
            verified_emails.append(email)

    for email in verified_emails[:3]:
        h = hashlib.md5(email.strip().lower().encode()).hexdigest()
        findings.append(Finding(
            kind="identity", source="email_header_intel",
            title="Generated email (Gravatar verified): " + email,
            url="https://www.gravatar.com/" + h,
            snippet="Pattern-generated email verified via Gravatar: " + email
                    + " for " + first + " " + last + " @ " + domain,
            evidence="profile_page", tier=1,
            data={"class": "email", "value": email},
            emit_lead={"kind": "email", "value": email},
        ))

    if not verified_emails:
        # Still emit the most likely pattern as a low-confidence lead
        most_likely = first.lower() + "." + last.lower() + "@" + domain
        findings.append(Finding(
            kind="signal", source="email_header_intel",
            title="Likely email (unverified): " + most_likely,
            url="https://hunter.io/email-verifier/" + most_likely,
            snippet="Pattern-generated email (not Gravatar verified): " + most_likely,
            evidence="profile_page", tier=2,
            data={"class": "metric",
                  "value": "likely_email=" + most_likely},
        ))

    return ModuleResult(findings=findings)
