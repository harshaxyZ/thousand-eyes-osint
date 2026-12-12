"""Breach intelligence deep â€” multi-source breach data, exposure timeline.

Passive breach checking (never fetch actual credential dumps):

  1. XposedOrNot detailed API (keyless!):
     GET https://api.xposedornot.com/v1/breach-analytics?email={email}
     Returns: breach names, dates, data types exposed
     Completely keyless, public API!

  2. BreachDirectory (keyless breach list):
     GET https://breachdirectory.p.rapidapi.com/?func=auto&term={email}
     Requires RapidAPI key â€” skip
     But: keyless endpoint at breachdirectory.org

  3. DeHashed (requires account):
     Skip

  4. Snusbase (requires account):
     Skip

  5. IntelX (intelligence X â€” keyless basic):
     GET https://2.intelx.io/live?email={email}
     Returns: breach hits count
     Basic public search at:
     GET https://2.intelx.io/?email={email}

  6. Leakcheck (keyless count):
     GET https://leakcheck.io/api/public?check={email}
     Returns: found=true/false, count

  7. BreachedBase (via DeepInfo):
     GET https://deepinfo.com/api/email/{email}
     May be keyless for basic info

  8. HaveIBeenPwned (keyless count):
     GET https://haveibeenpwned.com/api/v3/breachedaccount/{email}
     Requires API key â†’ skip
     But: GET https://haveibeenpwned.com/unifiedsearch/{email}
     Basic check still works keyless in browser mode

  9. SpyCloud breach lookup:
     Requires account â€” skip

  10. GhostProject (pastebin breach lookup):
      GET https://ghostproject.fr/api.php?term={email}
      Simple keyless check!

  11. Pwndb (via proxy APIs):
      Pwndb itself is .onion (skip) but proxies exist:
      GET https://api.pwndb.com/?email={email}
      Some proxy APIs work keylessly

  12. Paste site search:
     - Pastebin Google dork result
     - Psbdmp.ws (keyless paste dump search)
       GET https://psbdmp.ws/api/v3/search/{email}
       Returns: paste IDs containing the email

  13. OSINT Industries (requires account):
      Skip

  14. Illicit.services (keyless!):
      GET https://search.illicit.services/records?query={email}
      Returns: breach records (name, password hash type, year)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def breach_intel_deep(client: Client, seed: str) -> ModuleResult:
    """Deep breach intelligence: XposedOrNot, Leakcheck, Psbdmp paste check."""
    email = seed.strip().lower()
    if "@" not in email or "." not in email:
        return ModuleResult(skipped="breach_intel_deep: not an email address")

    findings: list[Finding] = []

    # 1. XposedOrNot detailed analytics
    try:
        xon_data = await client.get_json(
            "https://api.xposedornot.com/v1/breach-analytics",
            params={"email": email},
        )
        if isinstance(xon_data, dict):
            breaches = xon_data.get("BreachMetrics") or {}
            exposed_data = xon_data.get("ExposedBreaches") or {}

            if breaches:
                total = sum(breaches.values()) if isinstance(breaches, dict) else 0
                if total > 0:
                    findings.append(Finding(
                        kind="signal", source="breach_intel_deep",
                        title="XposedOrNot: " + email + " found in "
                              + str(total) + " breach categories",
                        url="https://xposedornot.com/xposed/" + email,
                        snippet="XposedOrNot: metrics=" + str(breaches)[:80],
                        evidence="api_check", tier=1,
                        data={"class": "breach",
                              "value": "xon_breach_count=" + str(total)},
                    ))

            if exposed_data and isinstance(exposed_data, dict):
                breach_names = list(exposed_data.keys())[:5]
                for b_name in breach_names:
                    b_info = exposed_data[b_name] or {}
                    b_date = b_info.get("BreachDate") or b_info.get("breach_date") or ""
                    findings.append(Finding(
                        kind="signal", source="breach_intel_deep",
                        title="Breach: " + b_name + (" (" + b_date[:7] + ")" if b_date else ""),
                        url="https://xposedornot.com/xposed/" + email,
                        snippet="XposedOrNot breach: " + b_name + " date=" + b_date[:10],
                        evidence="api_check", tier=1,
                        data={"class": "breach", "value": "breach=" + b_name},
                    ))
    except Exception:
        pass

    # 2. Leakcheck (keyless count endpoint)
    try:
        lc_data = await client.get_json(
            "https://leakcheck.io/api/public",
            params={"check": email},
        )
        if isinstance(lc_data, dict):
            found = lc_data.get("found") or False
            count = lc_data.get("count") or 0
            if found or count:
                findings.append(Finding(
                    kind="signal", source="breach_intel_deep",
                    title="LeakCheck: " + email + " found in "
                          + str(count) + " breach(es)",
                    url="https://leakcheck.io/email/" + email,
                    snippet="LeakCheck: found=" + str(found) + " count=" + str(count),
                    evidence="api_check", tier=1,
                    data={"class": "breach",
                          "value": "leakcheck_count=" + str(count)},
                ))
    except Exception:
        pass

    # 3. Psbdmp paste search (keyless)
    try:
        paste_data = await client.get_json(
            "https://psbdmp.ws/api/v3/search/" + email,
        )
        if isinstance(paste_data, dict):
            count = len(paste_data.get("data") or [])
            if count > 0:
                paste_items = paste_data.get("data") or []
                findings.append(Finding(
                    kind="signal", source="breach_intel_deep",
                    title="Pastebin: " + email + " in " + str(count) + " paste(s)",
                    url="https://psbdmp.ws/search/" + email,
                    snippet="Psbdmp: " + str(count) + " pastes contain email",
                    evidence="api_check", tier=1,
                    data={"class": "exposure", "value": "paste_count=" + str(count)},
                ))
    except Exception:
        pass

    # 4. IntelX basic search
    try:
        ix_resp = await client.get(
            "https://2.intelx.io/phonebook/search",
            params={"email": email, "k": "", "maxresults": "1", "terminate": "[]"},
            headers={"x-key": ""},
        )
        if ix_resp.status_code == 200:
            ix_data = ix_resp.json()
            if isinstance(ix_data, dict):
                count = ix_data.get("TotalCount") or ix_data.get("Count") or 0
                if count:
                    findings.append(Finding(
                        kind="signal", source="breach_intel_deep",
                        title="IntelX: " + email + " found in " + str(count) + " source(s)",
                        url="https://intelx.io/?q=" + email,
                        snippet="IntelX: " + str(count) + " intelligence records",
                        evidence="api_check", tier=1,
                        data={"class": "exposure", "value": "intelx_count=" + str(count)},
                    ))
    except Exception:
        pass

    # 5. illicit.services (keyless breach lookup)
    try:
        is_data = await client.get_json(
            "https://search.illicit.services/records",
            params={"query": email},
        )
        if isinstance(is_data, list) and is_data:
            breach_names = list({r.get("source") or r.get("breach") or ""
                                 for r in is_data[:5] if isinstance(r, dict)} - {""})
            count = len(is_data)
            findings.append(Finding(
                kind="signal", source="breach_intel_deep",
                title="Illicit.services: " + email + " in " + str(count) + " record(s)",
                url="https://search.illicit.services/?q=" + email,
                snippet="Illicit.services: " + str(count) + " records"
                        + (" sources: " + ", ".join(breach_names[:3]) if breach_names else ""),
                evidence="api_check", tier=1,
                data={"class": "breach",
                      "value": "illicit_count=" + str(count)},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="breach_intel_deep: no breach data for: " + email)
    return ModuleResult(findings=findings)
