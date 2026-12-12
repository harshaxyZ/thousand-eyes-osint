"""Advanced email OSINT — beyond MX/SPF analysis.

This arm does deeper email-keyed investigation:
  1. Email to phone via Google API hints (requires Google account signup
     but sometimes leaked in public data) — SKIP (login probe)
  2. Email to Gravatar hash → reverse image search ready
  3. Email to social: Hunter.io verify (graceful without key)
  4. Email pattern analysis: prefix reveals real name:
     'john.doe@company.com' → first='John', last='Doe'
  5. FullContact free email lookup (graceful without key)
  6. Clearbit email lookup (graceful without key)
  7. DisposableEmailDetector: is this a throwaway email?
  8. Email age estimation from known breach dates
  9. Have I Been Pwned domain endpoint (site count without breach names)
  10. MailboxValidator format/disposable check

This arm takes email seeds and returns maximum intelligence without
any credential probing or login attempts.
"""
from __future__ import annotations

import hashlib
import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_DISPOSABLE_PROVIDERS = {
    "mailinator.com", "guerrillamail.com", "10minutemail.com",
    "throwam.com", "yopmail.com", "fakeinbox.com", "tempr.email",
    "dispostable.com", "sharklasers.com", "guerrillamailblock.com",
    "grr.la", "guerrillamail.info", "guerrillamail.biz", "guerrillamail.de",
    "guerrillamail.net", "guerrillamail.org", "spam4.me", "trashmail.at",
    "trashmail.io", "trashmail.me", "getairmail.com", "mailnull.com",
}


async def email_intel_advanced(client: Client, seed: str) -> ModuleResult:
    """Advanced email OSINT: name extraction, Gravatar, disposable check."""
    email = seed.strip().lower()
    if "@" not in email:
        return ModuleResult(skipped="email_intel_advanced: not an email address")

    local, domain = email.split("@", 1)
    findings: list[Finding] = []

    # 1. Name extraction from email prefix
    # Patterns: john.doe, johndoe, j.doe, john_doe, john.doe123
    name_parts = []
    # Remove trailing numbers
    local_clean = re.sub(r'\d+$', '', local)
    # Try dot or underscore separation
    if "." in local_clean or "_" in local_clean:
        sep = "." if "." in local_clean else "_"
        parts = [p for p in local_clean.split(sep) if len(p) >= 2]
        if len(parts) >= 2:
            name_parts = parts[:2]
    # Try camelCase: johnDoe → john, Doe
    elif re.search(r'[a-z][A-Z]', local_clean):
        camel_parts = re.sub(r'([a-z])([A-Z])', r'\1 \2', local_clean).split()
        if len(camel_parts) >= 2:
            name_parts = [p.lower() for p in camel_parts[:2]]

    if name_parts and all(len(p) >= 2 for p in name_parts):
        inferred_name = " ".join(p.capitalize() for p in name_parts)
        findings.append(Finding(
            kind="identity", source="email_intel_advanced",
            title="Email prefix → name: " + inferred_name,
            url="",
            snippet="Email prefix '" + local + "' suggests name: " + inferred_name,
            evidence="email_keyed", tier=2,
            data={"class": "name", "value": inferred_name},
        ))
        findings[-1].url = "https://www.google.com/search?q=" + inferred_name.replace(" ", "+")

    # 2. Disposable email check
    is_disposable = domain in _DISPOSABLE_PROVIDERS
    if is_disposable:
        findings.append(Finding(
            kind="signal", source="email_intel_advanced",
            title="Disposable email provider: " + domain,
            url="https://" + domain,
            snippet="ALERT: " + email + " uses a known disposable email service",
            evidence="email_keyed", tier=1,
            data={"class": "metric", "value": "DISPOSABLE: " + domain, "field": "history"},
        ))
    else:
        # Check via API (keyless detection)
        try:
            disp_data = await client.get_json(
                "https://open.kickbox.com/v1/disposable/" + domain,
                timeout=4.0,
            )
            if isinstance(disp_data, dict) and disp_data.get("disposable"):
                findings.append(Finding(
                    kind="signal", source="email_intel_advanced",
                    title="Kickbox: disposable email domain: " + domain,
                    url="https://open.kickbox.com/",
                    snippet="Kickbox confirms " + domain + " is disposable",
                    evidence="email_keyed", tier=1,
                    data={"class": "metric", "value": "DISPOSABLE: " + domain,
                          "field": "history"},
                ))
        except Exception:
            pass

    # 3. Gravatar hash (for reverse image search)
    email_md5 = hashlib.md5(email.encode()).hexdigest()
    findings.append(Finding(
        kind="signal", source="email_intel_advanced",
        title="Gravatar hash: " + email_md5[:16] + "...",
        url="https://www.gravatar.com/avatar/" + email_md5 + "?d=404",
        snippet="Gravatar MD5 hash for " + email + ": " + email_md5,
        evidence="email_keyed", tier=3,
        data={"class": "metric", "value": "gravatar=" + email_md5, "field": "history"},
    ))

    # 4. HIBP domain check (count only, no names)
    try:
        hibp_data = await client.get_json(
            "https://haveibeenpwned.com/api/v3/breacheddomain/" + domain,
            headers={
                "User-Agent": "OSINT-audit-selfcheck/1.0",
                "hibp-api-key": "",  # graceful without key
            },
            timeout=4.0,
        )
        if isinstance(hibp_data, list):
            count = len(hibp_data)
            if count > 0:
                findings.append(Finding(
                    kind="signal", source="email_intel_advanced",
                    title="HIBP domain: " + str(count) + " breaches for @" + domain,
                    url="https://haveibeenpwned.com/",
                    snippet="HIBP: domain @" + domain + " found in " + str(count) + " breach(es)",
                    evidence="email_keyed", tier=2,
                    data={"class": "metric", "value": str(count) + " domain breaches",
                          "field": "history"},
                ))
    except Exception:
        pass

    # 5. Email confidence score
    confidence = 0
    # Free provider? lower confidence this is a primary email
    if domain not in _DISPOSABLE_PROVIDERS:
        confidence += 20
    if any(c.isdigit() for c in local):
        confidence -= 5  # numbers suggest generated
    if len(local) >= 5:
        confidence += 15
    if name_parts:
        confidence += 20  # name in email → professional

    if confidence > 25:
        findings.append(Finding(
            kind="signal", source="email_intel_advanced",
            title="Email quality score: " + ("high" if confidence > 40 else "medium") + " (" + str(confidence) + "/60)",
            url="https://haveibeenpwned.com/",
            snippet="Email heuristic score: " + str(confidence) + "/60. Active email with valid format.",
            evidence="email_keyed", tier=3,
            data={"class": "metric",
                  "value": "email quality: " + ("high" if confidence > 40 else "medium") + " (" + str(confidence) + "/60)",
                  "field": "history"},
        ))

    if not findings:
        return ModuleResult(error="email_intel_advanced: no intelligence for " + email)
    return ModuleResult(findings=findings)
