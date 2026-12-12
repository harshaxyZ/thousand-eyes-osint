"""Breach monitor intelligence — multi-platform breach and credential exposure detection.

Checks 15 breach databases and monitoring services using public / keyless APIs:

  1.  dehashed_intel      — DeHashed result-count scrape (email)
  2.  leakcheck_intel     — LeakCheck.io keyless public API (email)
  3.  spycloud_intel      — SpyCloud enriched-stats endpoint (email)
  4.  hashes_org_intel    — Hashes.org account lookup (email)
  5.  breachcompilation_intel — BreachCompilation mention search (email)
  6.  intelx_intel        — IntelX public search result count (email/handle)
  7.  leak_lookup_intel   — Leak-Lookup API (email)
  8.  weleakinfo_intel    — WeLeakInfo-style public endpoint (email)
  9.  snusbase_intel      — Snusbase JSON search (email)
  10. hashibi_intel       — Hashibi breach lookup (email)
  11. breach_directory_intel — BreachDirectory public API (email/handle)
  12. ghostproject_intel  — GhostProject breach API (email)
  13. h8mail_intel        — h8mail-style aggregated check (email)
  14. databreach_intel    — DataBreaches.net news mention search (email/handle)
  15. leakix_intel        — LeakIX infrastructure leak search (domain/email)
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


# ---------------------------------------------------------------------------
# 1. DeHashed
# ---------------------------------------------------------------------------
async def dehashed_intel(client: Client, seed: str) -> ModuleResult:
    """DeHashed: scrape result count for breach records."""
    h = seed.strip().lower()
    if "@" not in h:
        return ModuleResult(skipped="dehashed_intel: not an email")
    r = await client.get(
        f"https://dehashed.com/search?query={quote_plus(h)}",
        headers={**_UA, "Accept": "text/html"},
    )
    if r.status_code != 200:
        return ModuleResult()
    text = r.text or ""
    # Page shows "X results" or similar pattern
    match = re.search(r"(\d[\d,]*)\s+result", text, re.IGNORECASE)
    if not match:
        return ModuleResult()
    count_str = match.group(1).replace(",", "")
    try:
        count = int(count_str)
    except ValueError:
        return ModuleResult()
    if count == 0:
        return ModuleResult()
    url = f"https://dehashed.com/search?query={quote_plus(h)}"
    return ModuleResult(findings=[Finding(
        kind="breach", source="dehashed_intel",
        title=f"DeHashed: {h} — {count:,} breach records",
        url=url,
        snippet=f"DeHashed: {count:,} breach records found for {h}",
        evidence="breach_db", tier=1,
        data={"class": "breach", "platform": "dehashed",
              "value": h, "url": url, "count": count},
    )])


# ---------------------------------------------------------------------------
# 2. LeakCheck.io (keyless public API)
# ---------------------------------------------------------------------------

async def leakcheck_intel(client: Client, seed: str) -> ModuleResult:
    """LeakCheck.io: keyless public API — returns breach count for email."""
    h = seed.strip().lower()
    if "@" not in h:
        return ModuleResult(skipped="leakcheck_intel: not an email")
    r = await client.get(
        f"https://leakcheck.io/api/public?check={quote_plus(h)}",
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    found = d.get("found") or d.get("success")
    count = d.get("count") or d.get("sources") or 0
    if isinstance(count, list):
        count = len(count)
    if not found and not count:
        return ModuleResult()
    url = f"https://leakcheck.io/?q={quote_plus(h)}"
    return ModuleResult(findings=[Finding(
        kind="breach", source="leakcheck_intel",
        title=f"LeakCheck: {h} — {count} source(s)",
        url=url,
        snippet=f"LeakCheck.io: found=True count={count} for {h}",
        evidence="breach_db", tier=1,
        data={"class": "breach", "platform": "leakcheck",
              "value": h, "url": url, "count": count},
    )])


# ---------------------------------------------------------------------------
# 3. SpyCloud enriched stats
# ---------------------------------------------------------------------------

async def spycloud_intel(client: Client, seed: str) -> ModuleResult:
    """SpyCloud: check enriched-stats endpoint for breach count."""
    h = seed.strip().lower()
    if "@" not in h:
        return ModuleResult(skipped="spycloud_intel: not an email")
    r = await client.get(
        f"https://portal.spycloud.com/endpoint/enriched-stats/{quote_plus(h)}",
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    count = d.get("breach_count") or d.get("total") or d.get("hits") or 0
    if not count:
        return ModuleResult()
    url = f"https://spycloud.com/check-your-exposure/?email={quote_plus(h)}"
    return ModuleResult(findings=[Finding(
        kind="breach", source="spycloud_intel",
        title=f"SpyCloud: {h} — {count} breach record(s)",
        url=url,
        snippet=f"SpyCloud: {count} breach records found for {h}",
        evidence="breach_db", tier=1,
        data={"class": "breach", "platform": "spycloud",
              "value": h, "url": url, "count": count},
    )])


# ---------------------------------------------------------------------------
# 4. Hashes.org account lookup
# ---------------------------------------------------------------------------

async def hashes_org_intel(client: Client, seed: str) -> ModuleResult:
    """Hashes.org: account existence check for email."""
    h = seed.strip().lower()
    if "@" not in h:
        return ModuleResult(skipped="hashes_org_intel: not an email")
    r = await client.get(
        f"https://hashes.org/api/account?email={quote_plus(h)}",
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    exists = d.get("exists") or d.get("found") or d.get("account")
    if not exists:
        return ModuleResult()
    url = f"https://hashes.org/search.php?search={quote_plus(h)}&submit=Search"
    return ModuleResult(findings=[Finding(
        kind="breach", source="hashes_org_intel",
        title=f"Hashes.org: {h} account found",
        url=url,
        snippet=f"Hashes.org: account/email {h} exists in hash database",
        evidence="breach_db", tier=2,
        data={"class": "breach", "platform": "hashes_org",
              "value": h, "url": url},
    )])


# ---------------------------------------------------------------------------
# 5. BreachCompilation mention search
# ---------------------------------------------------------------------------

async def breachcompilation_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """BreachCompilation: search public breach compilation mentions."""
        h = seed.strip().lower()
        if "@" not in h:
            return ModuleResult(skipped="breachcompilation_intel: not an email")
        # Public search aggregator that indexes BreachCompilation
        r = await client.get(
            f"https://breachdirectory.org/?func=auto&term={quote_plus(h)}",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Look for breach count signals
        match = re.search(r"(\d+)\s+(?:result|breach|record|hit|match)", text, re.IGNORECASE)
        if not match:
            # Check for simple "found" indicator
            if "found" not in text.lower() and "breach" not in text.lower():
                return ModuleResult()
            count = 1
        else:
            try:
                count = int(match.group(1))
            except ValueError:
                count = 1
        if count == 0:
            return ModuleResult()
        url = f"https://breachdirectory.org/?func=auto&term={quote_plus(h)}"
        return ModuleResult(findings=[Finding(
            kind="breach", source="breachcompilation_intel",
            title=f"BreachCompilation: {h} found in breach data",
            url=url,
            snippet=f"BreachCompilation mention: {count} records for {h}",
            evidence="breach_db", tier=1,
            data={"class": "breach", "platform": "breachcompilation",
                  "value": h, "url": url, "count": count},
        )])


    # ---------------------------------------------------------------------------
    # 6. IntelX public search
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def intelx_intel(client: Client, seed: str) -> ModuleResult:
    """IntelX: public intelligence search for breach and leak exposure."""
    h = seed.strip().lower()
    # Works for email or username
    r = await client.get(
        f"https://2.intelx.io/live?email={quote_plus(h)}&maxresults=5&timeout=5"
        "&datefrom=&dateto=&sort=2&media=0",
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        # Try alternate endpoint
        r = await client.get(
            f"https://intelx.io/api?term={quote_plus(h)}&maxresults=1&timeout=5"
            "&datefrom=&dateto=&sort=2&media=0&terminate=",
            headers={**_UA, "Accept": "application/json"},
        )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    # IntelX may return {"records": N} or search status
    count = d.get("records") or d.get("total") or d.get("hits") or 0
    if isinstance(count, list):
        count = len(count)
    if not count:
        return ModuleResult()
    url = f"https://intelx.io/?s={quote_plus(h)}"
    return ModuleResult(findings=[Finding(
        kind="breach", source="intelx_intel",
        title=f"IntelX: {h} — {count} intelligence record(s)",
        url=url,
        snippet=f"IntelX public: {count} records for {h} (pastes, breaches, dark web)",
        evidence="breach_db", tier=1,
        data={"class": "breach", "platform": "intelx",
              "value": h, "url": url, "count": count},
    )])


# ---------------------------------------------------------------------------
# 7. Leak-Lookup
# ---------------------------------------------------------------------------

async def leak_lookup_intel(client: Client, seed: str) -> ModuleResult:
    """Leak-Lookup: public API search for email credential exposure."""
    h = seed.strip().lower()
    if "@" not in h:
        return ModuleResult(skipped="leak_lookup_intel: not an email")
    r = await client.get(
        "https://leak-lookup.com/api/search",
        params={"key": "TEMP", "type": "email_address", "query": h},
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    # API returns {"error": false, "message": {sources...}} or error
    if d.get("error") is True:
        return ModuleResult()
    message = d.get("message") or {}
    if isinstance(message, dict):
        count = sum(len(v) if isinstance(v, list) else 1 for v in message.values())
    elif isinstance(message, list):
        count = len(message)
    else:
        count = 1 if message else 0
    if not count:
        return ModuleResult()
    sources = list(message.keys())[:5] if isinstance(message, dict) else []
    url = f"https://leak-lookup.com/search"
    return ModuleResult(findings=[Finding(
        kind="breach", source="leak_lookup_intel",
        title=f"Leak-Lookup: {h} — {count} breach entry(ies)",
        url=url,
        snippet=f"Leak-Lookup: {count} records across {len(sources)} sources: "
                + (", ".join(sources[:3]) if sources else "unknown"),
        evidence="breach_db", tier=1,
        data={"class": "breach", "platform": "leak_lookup",
              "value": h, "url": url, "count": count,
              "sources": sources[:5]},
    )])


# ---------------------------------------------------------------------------
# 8. WeLeakInfo-style check
# ---------------------------------------------------------------------------

async def weleakinfo_intel(client: Client, seed: str) -> ModuleResult:
    """WeLeakInfo-style: check public breach lookup for email."""
    h = seed.strip().lower()
    if "@" not in h:
        return ModuleResult(skipped="weleakinfo_intel: not an email")
    # WeLeakInfo-style public endpoint
    r = await client.get(
        f"https://weleakinfo.to/api/v1/search?email={quote_plus(h)}&type=email",
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    count = d.get("count") or d.get("total") or d.get("results") or 0
    if isinstance(count, list):
        count = len(count)
    if not count:
        return ModuleResult()
    url = f"https://weleakinfo.to/search?email={quote_plus(h)}"
    return ModuleResult(findings=[Finding(
        kind="breach", source="weleakinfo_intel",
        title=f"WeLeakInfo: {h} — {count} breach record(s)",
        url=url,
        snippet=f"WeLeakInfo: {count} breach records for {h}",
        evidence="breach_db", tier=1,
        data={"class": "breach", "platform": "weleakinfo",
              "value": h, "url": url, "count": count},
    )])


# ---------------------------------------------------------------------------
# 9. Snusbase JSON API
# ---------------------------------------------------------------------------

async def snusbase_intel(client: Client, seed: str) -> ModuleResult:
    """Snusbase: JSON API search for email breach exposure."""
    h = seed.strip().lower()
    if "@" not in h:
        return ModuleResult(skipped="snusbase_intel: not an email")
    r = await client.get(
        "https://snusbase.com/api/search",
        params={"terms": h, "types": "email"},
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    results = d.get("results") or d.get("data") or d.get("hits") or {}
    count = 0
    if isinstance(results, dict):
        count = sum(len(v) if isinstance(v, list) else 1 for v in results.values())
    elif isinstance(results, list):
        count = len(results)
    if not count:
        return ModuleResult()
    url = f"https://snusbase.com/results?term={quote_plus(h)}&type=email"
    return ModuleResult(findings=[Finding(
        kind="breach", source="snusbase_intel",
        title=f"Snusbase: {h} — {count} breach entry(ies)",
        url=url,
        snippet=f"Snusbase: {count} breach records for {h}",
        evidence="breach_db", tier=1,
        data={"class": "breach", "platform": "snusbase",
              "value": h, "url": url, "count": count},
    )])


# ---------------------------------------------------------------------------
# 10. Hashibi breach lookup
# ---------------------------------------------------------------------------

async def hashibi_intel(client: Client, seed: str) -> ModuleResult:
    """Hashibi.com: breach lookup API for email."""
    h = seed.strip().lower()
    if "@" not in h:
        return ModuleResult(skipped="hashibi_intel: not an email")
    r = await client.get(
        f"https://hashibi.com/api/lookup?email={quote_plus(h)}",
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    found = d.get("found") or d.get("exposed") or d.get("breached")
    count = d.get("count") or d.get("total") or 0
    if not found and not count:
        return ModuleResult()
    url = f"https://hashibi.com/lookup?email={quote_plus(h)}"
    return ModuleResult(findings=[Finding(
        kind="breach", source="hashibi_intel",
        title=f"Hashibi: {h} found in breach database",
        url=url,
        snippet=f"Hashibi: email {h} exposed in breach data (count={count})",
        evidence="breach_db", tier=1,
        data={"class": "breach", "platform": "hashibi",
              "value": h, "url": url, "count": count},
    )])


# ---------------------------------------------------------------------------
# 11. BreachDirectory public API
# ---------------------------------------------------------------------------

async def breach_directory_intel(client: Client, seed: str) -> ModuleResult:
    """BreachDirectory: public API for email/username breach lookup."""
    h = seed.strip().lower()
    r = await client.get(
        f"https://breachdirectory.org/api?func=auto&term={quote_plus(h)}",
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        # Fall back to text parsing
        text = r.text or ""
        if "found" not in text.lower():
            return ModuleResult()
        d = {}
    success = d.get("success") or d.get("found")
    count = d.get("count") or d.get("size") or d.get("results") or 0
    if isinstance(count, list):
        count = len(count)
    if not success and not count:
        return ModuleResult()
    url = f"https://breachdirectory.org/?func=auto&term={quote_plus(h)}"
    return ModuleResult(findings=[Finding(
        kind="breach", source="breach_directory_intel",
        title=f"BreachDirectory: {h} — {count} breach record(s)",
        url=url,
        snippet=f"BreachDirectory: {count} breach records for {h}",
        evidence="breach_db", tier=1,
        data={"class": "breach", "platform": "breach_directory",
              "value": h, "url": url, "count": count},
    )])


# ---------------------------------------------------------------------------
# 12. GhostProject breach search
# ---------------------------------------------------------------------------

async def ghostproject_intel(client: Client, seed: str) -> ModuleResult:
    """GhostProject: breach search API for email."""
    h = seed.strip().lower()
    if "@" not in h:
        return ModuleResult(skipped="ghostproject_intel: not an email")
    r = await client.get(
        f"https://ghostproject.fr/api/search?email={quote_plus(h)}",
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        # Fallback
        r = await client.get(
            f"https://ghostproject.fr/api.php?term={quote_plus(h)}",
            headers=_UA,
        )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        text = r.text or ""
        if not text.strip() or "not found" in text.lower():
            return ModuleResult()
        d = {}
    results = d.get("results") or d.get("data") or d.get("hits") or []
    count = len(results) if isinstance(results, list) else (d.get("count") or 0)
    if not count:
        return ModuleResult()
    url = f"https://ghostproject.fr/?q={quote_plus(h)}"
    return ModuleResult(findings=[Finding(
        kind="breach", source="ghostproject_intel",
        title=f"GhostProject: {h} — {count} breach record(s)",
        url=url,
        snippet=f"GhostProject: {count} breach/paste records found for {h}",
        evidence="breach_db", tier=1,
        data={"class": "breach", "platform": "ghostproject",
              "value": h, "url": url, "count": count},
    )])


# ---------------------------------------------------------------------------
# 13. h8mail-style aggregated check
# ---------------------------------------------------------------------------

async def h8mail_intel(client: Client, seed: str) -> ModuleResult:
    """h8mail-style: aggregated breach check via public XposedOrNot + LeakCheck."""
    h = seed.strip().lower()
    if "@" not in h:
        return ModuleResult(skipped="h8mail_intel: not an email")
    findings: list[Finding] = []

    # XposedOrNot — keyless
    try:
        r = await client.get(
            f"https://api.xposedornot.com/v1/check-email/{quote_plus(h)}",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code == 200:
            try:
                d = r.json() or {}
            except Exception:
                d = {}
            exposed = d.get("exposed_data") or d.get("ExposedData") or []
            if isinstance(exposed, list) and len(exposed) > 0:
                url_x = f"https://xposedornot.com/xposed/{quote_plus(h)}"
                findings.append(Finding(
                    kind="breach", source="h8mail_intel",
                    title=f"h8mail[XposedOrNot]: {h} — {len(exposed)} breach(es)",
                    url=url_x,
                    snippet=f"XposedOrNot: {len(exposed)} breaches for {h}: "
                            + ", ".join(str(b) for b in exposed[:3]),
                    evidence="breach_db", tier=1,
                    data={"class": "breach", "platform": "xposedornot_via_h8mail",
                          "value": h, "url": url_x, "count": len(exposed)},
                ))
    except Exception:
        pass

    # EmailRep.io — keyless basic check
    try:
        r2 = await client.get(
            f"https://emailrep.io/{quote_plus(h)}",
            headers={**_UA, "Accept": "application/json"},
        )
        if r2.status_code == 200:
            try:
                d2 = r2.json() or {}
            except Exception:
                d2 = {}
            profiles = d2.get("details", {})
            credentials_leaked = profiles.get("credentials_leaked") or False
            profiles_exists = d2.get("profiles") or []
            if credentials_leaked:
                url_e = f"https://emailrep.io/{quote_plus(h)}"
                findings.append(Finding(
                    kind="breach", source="h8mail_intel",
                    title=f"h8mail[EmailRep]: {h} — credentials leaked",
                    url=url_e,
                    snippet=f"EmailRep: credentials_leaked=True profiles={len(profiles_exists)}",
                    evidence="breach_db", tier=1,
                    data={"class": "breach", "platform": "emailrep_via_h8mail",
                          "value": h, "url": url_e},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult()
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 14. DataBreaches.net news mentions
# ---------------------------------------------------------------------------

async def databreach_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """DataBreaches.net: search news mentions for breach coverage."""
        h = seed.strip().lower()
        # Works for domain, company name, or handle — extract domain if email
        query = h.split("@")[1] if "@" in h else h
        r = await client.get(
            f"https://www.databreaches.net/?s={quote_plus(query)}",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        text = r.text or ""
        # Count number of article results
        matches = re.findall(r'<article\s', text, re.IGNORECASE)
        count = len(matches)
        if count == 0:
            # Check for any results at all
            if "no results" in text.lower() or "nothing found" in text.lower():
                return ModuleResult()
            if query.lower() not in text.lower():
                return ModuleResult()
            count = 1
        url = f"https://www.databreaches.net/?s={quote_plus(query)}"
        return ModuleResult(findings=[Finding(
            kind="breach", source="databreach_intel",
            title=f"DataBreaches.net: {query} — {count} news article(s)",
            url=url,
            snippet=f"DataBreaches.net: {count} news reports mentioning {query}",
            evidence="news_mention", tier=2,
            data={"class": "breach", "platform": "databreaches_net",
                  "value": query, "url": url, "count": count},
        )])


    # ---------------------------------------------------------------------------
    # 15. LeakIX infrastructure leaks
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def leakix_intel(client: Client, seed: str) -> ModuleResult:
    """LeakIX: search infrastructure leaks for domain or email."""
    h = seed.strip().lower()
    # Extract domain if email
    query = h.split("@")[1] if "@" in h else h
    # Remove protocols
    query = re.sub(r"^https?://", "", query).split("/")[0]
    if "." not in query:
        return ModuleResult(skipped="leakix_intel: no domain")
    r = await client.get(
        f"https://leakix.net/api/host-search?q={quote_plus(query)}&page=0&scope=total_hits",
        headers={**_UA, "Accept": "application/json"},
    )
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
    except Exception:
        return ModuleResult()
    total = d.get("total_hits") or d.get("total") or d.get("hits") or 0
    if isinstance(total, dict):
        total = total.get("value") or 0
    if not total:
        return ModuleResult()
    url = f"https://leakix.net/search?q={quote_plus(query)}&scope=leak"
    return ModuleResult(findings=[Finding(
        kind="exposure", source="leakix_intel",
        title=f"LeakIX: {query} — {total} infrastructure leak(s)",
        url=url,
        snippet=f"LeakIX: {total} infrastructure leaks/exposures found for {query}",
        evidence="api_check", tier=1,
        data={"class": "breach", "platform": "leakix",
              "value": query, "url": url, "count": total},
    )])

