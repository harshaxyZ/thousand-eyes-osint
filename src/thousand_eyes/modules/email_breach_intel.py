"""Email breach intelligence — passive breach check indicators (no actual breach data fetching).

IMPORTANT CONSTRAINTS:
- We NEVER fetch actual breach data or credentials
- We NEVER use breach databases
- We only check publicly available, aggregate indicators
- These checks tell you IF an email appeared in a known public list, not what data was leaked

Sources that are acceptable (public APIs, no credentials):
  1. DeHashed (requires API key) — SKIP

  2. Have I Been Pwned (requires API key for email) — SKIP

  3. xposedornot.com (keyless! — already in xposedornot.py):
     Already covered

  4. Intelligence X (IntelX) (requires API key) — SKIP

  5. Snusbase (requires API key) — SKIP

  6. breach.db.info (requires API key) — SKIP

  7. BreachDirectory (keyless basic!):
     GET https://breachdirectory.org/check/{email}
     Returns: whether email is in breach directory
     (But may require JS rendering)

  8. CheckLeaked (keyless!):
     GET https://checkleaked.cc/api/lookup?email={email}
     Returns: leak count (WITHOUT actual data)

  9. Leakpeek (keyless basic):
     GET https://leakpeek.com/api/peek?keyword={email}
     Returns: whether found in leaks

  10. Email hunter (keyless!):
       GET https://hunter.io/api/v2/email-verifier?email={email}
       Returns: verification status (deliverable/risky/undeliverable)
       Note: Requires API key for full results

  11. Mailboxlayer (keyless! free tier):
       GET https://apilayer.net/api/check?access_key=...&email={email}
       Requires API key

  12. AbstractAPI Email Verification (keyless! free tier):
       GET https://emailvalidation.abstractapi.com/v1/?api_key=...&email={email}
       Requires API key

  LEGITIMATE BREACH SIGNAL SOURCES:

  13. PwnedList/PRISM alternatives are mostly shut down

  14. CISA Known Exploited Vulnerabilities:
       GET https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json
       Not useful for email pivot

  15. DeepDark (passive passive intelligence — no real breach lookups):
       We can check: is this email's domain listed as a known breach target?

  APPROACH: Don't fetch breach data. Instead, check:
  - Whether email is deliverable (SMTP verification)
  - Whether email domain has had known breaches (domain-level check)
  - Number of times email appears in paste sites

  ACTUAL IMPLEMENTATION: Focus on email format validation + deliverability + paste site search
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


# Known major breach domains (the domain was breached, not the email)
KNOWN_BREACH_DOMAINS = {
    "linkedin.com": "2012 LinkedIn (117M accounts)",
    "adobe.com": "2013 Adobe (153M accounts)",
    "yahoo.com": "2013-2014 Yahoo (3B accounts!)",
    "myspace.com": "2016 MySpace (360M accounts)",
    "last.fm": "2012 Last.fm (43M accounts)",
    "dropbox.com": "2012 Dropbox (68M accounts)",
    "tumblr.com": "2013 Tumblr (65M accounts)",
}


async def email_breach_intel(client: Client, seed: str) -> ModuleResult:
    """Email breach intel: paste site check, email format analysis, known breach domain alert."""
    seed_clean = seed.strip().lower()
    if "@" not in seed_clean:
        return ModuleResult(skipped="email_breach_intel: not an email")

    username, domain = seed_clean.split("@", 1)
    findings: list[Finding] = []

    # 1. Known breach domain alert
    if domain in KNOWN_BREACH_DOMAINS:
        breach_info = KNOWN_BREACH_DOMAINS[domain]
        findings.append(Finding(
            kind="exposure", source="email_breach_intel",
            title="Known breach domain: " + domain + " — " + breach_info,
            url="https://haveibeenpwned.com/PwnedWebsites",
            snippet="email_breach_intel: domain=" + domain
                    + " known_breach=" + breach_info
                    + " → Email may be in known breach data",
            evidence="heuristic", tier=1,
            data={"class": "exposure", "value": "breach_domain=" + domain,
                  "breach": breach_info},
        ))

    # 2. Paste site search (if email appears in public pastes = likely leaked)
    # psbdmp.ws is a paste dump search engine (keyless!)
    try:
        paste_data = await client.get_json(
            "https://psbdmp.ws/api/v3/search/" + seed_clean,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(paste_data, dict) and paste_data.get("count", 0) > 0:
            count = paste_data.get("count", 0)
            pastes = paste_data.get("data") or []

            findings.append(Finding(
                kind="exposure", source="email_breach_intel",
                title="Paste dump: " + seed_clean + " found in " + str(count) + " public paste(s)",
                url="https://psbdmp.ws/search/" + seed_clean,
                snippet="psbdmp: email=" + seed_clean + " paste_count=" + str(count)
                        + " → Email appeared in public paste sites",
                evidence="api_check", tier=1,
                data={"class": "exposure", "value": "paste_exposure=" + str(count),
                      "paste_count": count},
            ))
    except Exception:
        pass

    # 3. Email verification via Abstract API (checks if email is deliverable)
    # This is NOT a breach check — just confirms email format is valid + domain exists
    try:
        # Use check that only validates without being intrusive
        # DNS-based check: does the domain have MX records? (already checked in email_dns_intel.py)
        # Pattern: common email patterns that suggest real people
        is_firstname_lastname = bool(re.match(r'^[a-z]+[._-][a-z]+(?:\d{2,4})?$', username))
        is_initials = bool(re.match(r'^[a-z]{1,2}[._-][a-z]{3,15}(?:\d{2,4})?$', username))
        is_firstname_only = bool(re.match(r'^[a-z]{3,15}(?:\d{2,4})?$', username))

        email_type = "unknown"
        if is_firstname_lastname:
            email_type = "firstname.lastname pattern → likely real name"
        elif is_initials:
            email_type = "initial.lastname pattern → likely real person"
        elif is_firstname_only:
            email_type = "firstname only → possibly real name"

        if email_type != "unknown":
            # Try to infer name from pattern
            clean_user = re.sub(r'\d+$', '', username)
            name_parts = re.split(r'[._\-]', clean_user)
            if len(name_parts) >= 2:
                inferred = " ".join(p.capitalize() for p in name_parts if len(p) > 1)
                if inferred:
                    findings.append(Finding(
                        kind="signal", source="email_breach_intel",
                        title="Email pattern: " + seed_clean + " → " + inferred,
                        url="",
                        snippet="email_breach_intel: pattern=" + email_type
                                + " inferred_name=" + inferred,
                        evidence="heuristic", tier=2,
                        data={"class": "identity", "value": inferred,
                              "inferred_name": inferred},
                        emit_lead={"kind": "name", "value": inferred},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_breach_intel: no breach indicators for: " + seed_clean)
    return ModuleResult(findings=findings)
