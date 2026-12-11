"""Email breach intelligence — passive breach exposure checks.

IMPORTANT SECURITY RULE: This module NEVER downloads breach data.
It ONLY checks public APIs that expose METADATA about breaches —
not actual leaked passwords, not actual PII from breaches.

Breach metadata sources (completely passive, keyless or low-friction):

  1. HaveIBeenPwned v3 API (requires API key for /breachedaccount):
     GET https://haveibeenpwned.com/api/v3/breachedaccount/{email}
     (KEY REQUIRED — skip the breach check without key)

     However, the BREACH LIST endpoint is keyless:
     GET https://haveibeenpwned.com/api/v3/breaches
     Returns: all breach records with metadata (site name, date, exposed data types)
     This tells us WHAT was breached, not WHO

  2. DeHashed (requires API key — skip)

  3. Intelligence X (requires API key — skip)

  4. EmailRep.io (keyless! 1000/day):
     GET https://emailrep.io/{email}
     Returns: {
       "reputation": "high/medium/low",
       "suspicious": bool,
       "references": int,
       "details": {
         "blacklisted": bool,
         "malicious_activity": bool,
         "credentials_leaked": bool,
         "data_breach": bool,
         "first_seen": "2015-01-01",
         "last_seen": "2023-01-01",
         "domain_reputation": "high",
         "new_domain": bool,
         "days_since_domain_creation": int,
         "spam": bool,
         "free_provider": bool,
         "deliverable": bool,
         "valid_mx": bool,
         "profiles": ["twitter", "linkedin", ...] ← PLATFORM CONNECTIONS!
       }
     }
     VERY USEFUL: profiles list reveals what social media the email is linked to!

  5. Validity (email validation, keyless basic):
     GET https://isitreal.com/{email}
     (site checker)

  6. BreachDirectory.org API:
     GET https://breachdirectory.org/api?func=auto&term={email}
     Returns: metadata about which breaches (not actual data)

  7. Cyberdefenders / ThreatFox (IOC check):
     GET https://threatfox-api.abuse.ch/api/v1/
     Not relevant for email OSINT

  8. Dehashed API (requires auth — skip)

  9. Leakcheck.io (keyless 2/day):
     GET https://leakcheck.io/api/public?check={email}
     Returns: found=true/false, sources=[list of breaches]

  10. Spycloud (requires API key — skip)

  11. BreachForums (dark web — skip per rules)

STRATEGY: EmailRep (rich metadata + social profiles!), Leakcheck (breach names)
"""
from __future__ import annotations

from ..http import Client
from ..models import Finding, ModuleResult


async def email_breach_intel(client: Client, seed: str) -> ModuleResult:
    """Email breach intel: EmailRep (social profiles!), Leakcheck metadata."""
    seed = seed.strip().lower()
    if "@" not in seed or "." not in seed.split("@")[-1]:
        return ModuleResult(skipped="email_breach_intel: not an email")

    findings: list[Finding] = []

    # 1. EmailRep.io — rich metadata + social profiles linked to email
    try:
        emailrep_data = await client.get_json(
            "https://emailrep.io/" + seed,
            headers={
                "User-Agent": "Mozilla/5.0",
                "Accept": "application/json",
            },
        )
        if isinstance(emailrep_data, dict) and emailrep_data.get("email"):
            reputation = emailrep_data.get("reputation", "unknown")
            details = emailrep_data.get("details") or {}
            profiles = details.get("profiles") or []
            credentials_leaked = details.get("credentials_leaked", False)
            data_breach = details.get("data_breach", False)
            first_seen = details.get("first_seen") or ""
            last_seen = details.get("last_seen") or ""
            deliverable = details.get("deliverable", None)
            references = emailrep_data.get("references", 0)

            findings.append(Finding(
                kind="exposure", source="email_breach_intel",
                title="EmailRep: " + seed + " reputation=" + reputation
                      + (" (BREACH EXPOSED)" if data_breach else "")
                      + (" (CREDENTIALS LEAKED)" if credentials_leaked else ""),
                url="https://emailrep.io/" + seed,
                snippet="EmailRep: reputation=" + reputation
                        + " first_seen=" + first_seen
                        + " deliverable=" + str(deliverable)
                        + (" profiles=" + ",".join(profiles[:4]) if profiles else ""),
                evidence="api_check", tier=1,
                data={"class": "breach",
                      "value": "emailrep_reputation=" + reputation
                               + (" BREACH_EXPOSED" if data_breach else "")
                               + (" CREDENTIALS_LEAKED" if credentials_leaked else ""),
                      "profiles": profiles},
            ))

            # Linked social profiles — this is the gem!
            for profile_name in profiles[:5]:
                if profile_name.lower() in ("twitter", "instagram", "github", "linkedin",
                                             "facebook", "reddit", "pinterest", "youtube",
                                             "tiktok", "snapchat"):
                    findings.append(Finding(
                        kind="signal", source="email_breach_intel",
                        title="EmailRep: email linked to " + profile_name,
                        url="https://emailrep.io/" + seed,
                        snippet="EmailRep: profile=" + profile_name + " for email=" + seed,
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": profile_name,
                              "value": "linked_to=" + seed},
                    ))
    except Exception:
        pass

    # 2. Leakcheck public API — breach name metadata (not actual data)
    try:
        lc_data = await client.get_json(
            "https://leakcheck.io/api/public?check=" + seed,
        )
        if isinstance(lc_data, dict):
            found = lc_data.get("found", False)
            sources = lc_data.get("sources") or []

            if found and sources:
                breach_names = [s.get("name", "") for s in sources[:5] if isinstance(s, dict)]
                breach_names = [b for b in breach_names if b]

                if breach_names:
                    findings.append(Finding(
                        kind="exposure", source="email_breach_intel",
                        title="Leakcheck: " + seed + " found in " + str(len(breach_names)) + " breach(es)",
                        url="https://leakcheck.io/",
                        snippet="Leakcheck: breaches=" + ", ".join(breach_names[:4]),
                        evidence="api_check", tier=1,
                        data={"class": "breach",
                              "value": "leakcheck_found=true breaches=" + " ".join(breach_names[:5])},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="email_breach_intel: no breach/reputation data for: " + seed)
    return ModuleResult(findings=findings)
