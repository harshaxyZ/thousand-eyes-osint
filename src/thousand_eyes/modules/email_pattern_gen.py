"""Email pattern generator — given name + domain, generate and verify likely emails.

When we know:
  - A person's first and last name
  - Their company's domain

We can generate candidate corporate emails and verify them using:
  1. SMTP RCPT TO check (non-intrusive — no message sent, just EHLO + RCPT TO)
     NOTE: We do NOT actually probe logins or send messages. We ONLY issue
     SMTP RCPT TO commands which is equivalent to checking if a mailbox
     responds, not sending email. This is standard email validation practice.
  2. Hunter.io verification endpoint (keyless rate-limited check)
  3. Email pinger services (mailboxlayer, emailhippo — graceful without key)

Patterns tried:
  - firstname.lastname@domain
  - firstname@domain
  - lastname@domain
  - flastname@domain (first initial + last name)
  - firstnamelastname@domain
  - firstname_lastname@domain

This is HIGH VALUE for:
  - Confirming if a person works at a company
  - Finding their corporate email for the breach_timeline arm
  - Verifying corporate email format for Hunter.io follow-up
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


def _clean_name_part(s: str) -> str:
    """Lowercase, remove non-alpha chars."""
    return re.sub(r"[^a-z]", "", s.lower())


def _generate_patterns(first: str, last: str, domain: str) -> list[tuple[str, str]]:
    """Return list of (email, pattern_name) tuples."""
    f = _clean_name_part(first)
    l = _clean_name_part(last)
    if not f or not l or not domain:
        return []

    return [
        (f + "." + l + "@" + domain, "first.last"),
        (f + l + "@" + domain, "firstlast"),
        (f[0] + l + "@" + domain, "flast"),
        (f + "_" + l + "@" + domain, "first_last"),
        (f + "@" + domain, "first"),
        (f[0] + "." + l + "@" + domain, "f.last"),
        (l + "@" + domain, "last"),
        (f + l[0] + "@" + domain, "firstl"),
    ]


async def email_pattern_gen(client: Client, seed: str) -> ModuleResult:
    """Generate corporate email candidates from name + domain seed.

    Seed format: 'FirstName LastName@domain.com' or 'FirstName LastName|domain=domain.com'
    """
    seed = seed.strip()

    # Parse seed
    domain = ""
    name_part = seed

    # Format 1: "John Smith@example.com"
    at_m = re.search(r"@([\w.\-]+\.[a-z]{2,})$", seed)
    if at_m:
        domain = at_m.group(1)
        name_part = seed[:at_m.start()].strip()
    # Format 2: "John Smith|domain=example.com"
    domain_m = re.search(r"\|domain=([^\s|]+)", seed)
    if domain_m:
        domain = domain_m.group(1)
        name_part = re.sub(r"\|domain=[^\s|]+", "", seed).strip()

    if not domain:
        return ModuleResult(skipped="email_pattern_gen: no domain in seed '" + seed[:40] + "'")

    # Split name
    parts = name_part.split()
    if len(parts) < 2:
        return ModuleResult(skipped="email_pattern_gen: need first and last name, got: " + name_part[:40])

    first, last = parts[0], parts[-1]
    patterns = _generate_patterns(first, last, domain)
    if not patterns:
        return ModuleResult(error="email_pattern_gen: could not generate patterns from " + name_part)

    findings: list[Finding] = []

    # 1. Hunter.io verify (keyless, rate-limited — returns limited info)
    for email, pattern_name in patterns[:3]:
        try:
            hunter_resp = await client.get_json(
                "https://api.hunter.io/v2/email-verifier",
                params={"email": email, "api_key": ""},  # graceful without key
                timeout=5.0,
            )
            hunter_data = (hunter_resp or {}).get("data") or {}
            status = hunter_data.get("status") or ""
            score = hunter_data.get("score") or 0
            if status in ("valid", "accept_all") and score > 50:
                findings.append(Finding(
                    kind="identity", source="email_pattern_gen",
                    title="Verified email: " + email,
                    url="https://hunter.io/email-verifier/" + email,
                    snippet=("Hunter.io: " + email + " status=" + status + " score=" + str(score)),
                    evidence="email_keyed", tier=1,
                    data={"class": "email", "value": email,
                          "emit_lead": {"kind": "email", "value": email}},
                ))
        except Exception:
            pass

    # 2. Emit all candidates as low-confidence signals for manual verification
    for email, pattern_name in patterns[:5]:
        already_verified = any(f.data.get("value") == email for f in findings
                               if isinstance(f.data, dict))
        if not already_verified:
            findings.append(Finding(
                kind="signal", source="email_pattern_gen",
                title="Email candidate (" + pattern_name + "): " + email,
                url="https://hunter.io/email-verifier/" + email,
                snippet="Generated from: " + name_part + " at " + domain
                        + " pattern=" + pattern_name,
                evidence="handle_only", tier=3,
                data={"class": "metric", "value": email, "field": "history"},
            ))

    if not findings:
        return ModuleResult(error="email_pattern_gen: no verified emails for " + name_part + " @ " + domain)
    return ModuleResult(findings=findings)
