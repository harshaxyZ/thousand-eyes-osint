"""Dark web mention monitoring and leak detection arms.

Monitors clearnet-accessible dark web intelligence aggregators,
paste sites, and leak search engines — strictly passive.
No .onion access. No credential fetching.
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _is_email(seed: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", seed))


async def intelx_public_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """IntelX public search (clearnet, no dump fetching)."""
        h = _h(seed)
        url = f"https://intelx.io/?s={seed}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for result count in page JSON
        count_m = re.search(r'"total"\s*:\s*(\d+)', r.text)
        if not count_m:
            return ModuleResult()
        count = int(count_m.group(1))
        if count == 0:
            return ModuleResult()
        snippet = f"IntelX: {count} mentions of '{h}' in public search"
        return ModuleResult(findings=[Finding(
            kind="breach", source="intelx_public_intel",
            title=f"IntelX: {h}",
            url=url,
            snippet=snippet,
            evidence="breach_db", tier=1,
            data={"class": "data_exposure", "platform": "intelx",
                  "value": h, "url": url, "count": count},
        )])
    except Exception:
        return ModuleResult()

async def psbdmp_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PSBDMP paste search (Pastebin dump monitor)."""
        h = _h(seed)
        r = await client.get(
            f"https://psbdmp.ws/api/search/{h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = d.get("data") or []
        if not data:
            return ModuleResult()
        count = len(data)
        latest_id = data[0].get("id") or "" if data else ""
        url = f"https://psbdmp.ws/dump/{latest_id}" if latest_id else f"https://psbdmp.ws/search/{h}"
        snippet = f"PSBDMP paste dump: {count} pastes containing '{h}'"
        if latest_id:
            snippet += f" — latest: {url}"
        return ModuleResult(findings=[Finding(
            kind="breach", source="psbdmp_deep_intel",
            title=f"PSBDMP: {h}",
            url=url,
            snippet=snippet,
            evidence="breach_db", tier=1,
            data={"class": "data_exposure", "platform": "psbdmp",
                  "value": h, "url": url, "count": count},
        )])
    except Exception:
        return ModuleResult()

async def leakix_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """LeakIX infrastructure leak search (domain/IP leaks)."""
        h = _h(seed)
        if "." not in h:
            return ModuleResult(skipped="leakix_deep_intel: not a domain/IP")
        r = await client.get(
            f"https://leakix.net/api/host/{h}",
            headers={"Accept": "application/json",
                     "api-key": ""}
        )
        if r.status_code == 200:
            d = r.json() or {}
            events = d.get("Events") or []
            if events:
                count = len(events)
                url = f"https://leakix.net/host/{h}"
                plugin = events[0].get("plugin") or ""
                snippet = f"LeakIX: {h} — {count} infrastructure leaks"
                if plugin:
                    snippet += f" (e.g. {plugin})"
                return ModuleResult(findings=[Finding(
                    kind="breach", source="leakix_deep_intel",
                    title=f"LeakIX: {h}",
                    url=url,
                    snippet=snippet,
                    evidence="breach_db", tier=1,
                    data={"class": "data_exposure", "platform": "leakix",
                          "value": h, "url": url, "count": count},
                )])
        # Fallback: search endpoint
        r2 = await client.get(
            f"https://leakix.net/api/search?q=host:{h}&page=0&scope=total_hits",
            headers={"Accept": "application/json"}
        )
        if r2.status_code != 200:
            return ModuleResult()
        d2 = r2.json() or {}
        hits = d2.get("total_hits") or 0
        if not hits:
            return ModuleResult()
        url = f"https://leakix.net/search?q=host:{h}"
        snippet = f"LeakIX search: {hits} infrastructure exposure records for {h}"
        return ModuleResult(findings=[Finding(
            kind="breach", source="leakix_deep_intel",
            title=f"LeakIX: {h}",
            url=url,
            snippet=snippet,
            evidence="breach_db", tier=1,
            data={"class": "data_exposure", "platform": "leakix",
                  "value": h, "url": url, "count": hits},
        )])
    except Exception:
        return ModuleResult()

async def dehashed_public_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """DeHashed breach search public page (result count only, no dump)."""
        h = _h(seed)
        url = f"https://dehashed.com/search?query={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for total entries count
        count_m = re.search(r'(\d[\d,]+)\s+(?:entries?|results?|records?)', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = count_m.group(1).replace(",", "")
        snippet = f"DeHashed: {count} breach entries for '{h}'"
        return ModuleResult(findings=[Finding(
            kind="breach", source="dehashed_public_intel",
            title=f"DeHashed: {h}",
            url=url,
            snippet=snippet,
            evidence="breach_db", tier=1,
            data={"class": "data_exposure", "platform": "dehashed",
                  "value": h, "url": url, "count": int(count)},
        )])
    except Exception:
        return ModuleResult()

async def raidforums_archive_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """RaidForums archive search via web.archive.org."""
        h = _h(seed)
        url = f"https://web.archive.org/web/*/raidforums.com/search.php?uid={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+(?:results?|pages?)', r.text, re.I)
        if not count_m:
            return ModuleResult()
        snippet = f"RaidForums archive: {count_m.group(1)} archived pages mentioning '{h}'"
        return ModuleResult(findings=[Finding(
            kind="breach", source="raidforums_archive_intel",
            title=f"RaidForums archive: {h}",
            url=url,
            snippet=snippet,
            evidence="web_archive", tier=2,
            data={"class": "data_exposure", "platform": "raidforums_archive",
                  "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def have_i_been_pwned_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Have I Been Pwned API v3 (keyless breach count)."""
        if not _is_email(seed):
            return ModuleResult(skipped="have_i_been_pwned_intel: not an email")
        r = await client.get(
            f"https://haveibeenpwned.com/api/v3/breachedaccount/{seed}?truncateResponse=true",
            headers={"hibp-api-key": "", "User-Agent": "thousand-eyes/1.0"}
        )
        if r.status_code == 404:
            return ModuleResult()  # Not in any breach
        if r.status_code == 200:
            breaches = r.json() or []
            count = len(breaches)
            names = [b.get("Name") or "" for b in breaches[:5]]
            url = f"https://haveibeenpwned.com/account/{seed}"
            snippet = f"HIBP: {seed} in {count} breaches"
            if names:
                snippet += f": {', '.join(filter(None, names))}"
            return ModuleResult(findings=[Finding(
                kind="breach", source="have_i_been_pwned_intel",
                title=f"HIBP: {seed} in {count} breaches",
                url=url,
                snippet=snippet,
                evidence="email_keyed", tier=1,
                data={"class": "breach", "platform": "hibp",
                      "value": seed, "url": url,
                      "breach_count": count,
                      "breach_names": names},
            )])
        # 401 = no API key but email exists
        if r.status_code == 401:
            url = f"https://haveibeenpwned.com/account/{seed}"
            return ModuleResult(findings=[Finding(
                kind="breach", source="have_i_been_pwned_intel",
                title=f"HIBP: {seed}",
                url=url,
                snippet=f"HIBP: {seed} exists in breach database (API key needed for details)",
                evidence="email_keyed", tier=2,
                data={"class": "breach", "platform": "hibp",
                      "value": seed, "url": url},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()

async def xposedornot_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """XposedOrNot free breach search API (no key)."""
        if not _is_email(seed):
            return ModuleResult(skipped="xposedornot_intel: not an email")
        r = await client.get(
            f"https://api.xposedornot.com/v1/check-email/{seed}",
            headers={"Accept": "application/json"}
        )
        if r.status_code == 404:
            return ModuleResult()
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        breaches = d.get("breaches") or []
        count = len(breaches)
        if count == 0:
            return ModuleResult()
        names = breaches[:5]
        url = f"https://xposedornot.com/xposed/{seed}"
        snippet = f"XposedOrNot: {seed} in {count} breaches: {', '.join(str(n) for n in names)}"
        return ModuleResult(findings=[Finding(
            kind="breach", source="xposedornot_intel",
            title=f"XposedOrNot: {seed} in {count} breaches",
            url=url,
            snippet=snippet,
            evidence="email_keyed", tier=1,
            data={"class": "breach", "platform": "xposedornot",
                  "value": seed, "url": url,
                  "breach_count": count, "breach_names": names},
        )])
    except Exception:
        return ModuleResult()

