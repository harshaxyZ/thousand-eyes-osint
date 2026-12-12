"""Stack Exchange network deep intelligence — 15 arms.

Each arm queries a different Stack Exchange site for the same username,
using the keyless public API (300 req/day without key, compressed).

Sites covered:
  stackoverflow, meta.stackexchange, superuser, serverfault,
  askubuntu, security, mathoverflow, devops, apple, android,
  gaming, travel, cooking, movies, networkengineering
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
_SE_BASE = "https://api.stackexchange.com/2.3/users"


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _build_finding(h: str, site: str, site_label: str, base_url: str, item: dict) -> Finding:
    display_name = item.get("display_name") or h
    reputation = item.get("reputation") or 0
    badges = item.get("badge_counts") or {}
    gold = badges.get("gold") or 0
    silver = badges.get("silver") or 0
    bronze = badges.get("bronze") or 0
    answer_count = item.get("answer_count") or 0
    question_count = item.get("question_count") or 0
    location = item.get("location") or ""
    user_id = item.get("user_id") or 0
    link = item.get("link") or f"{base_url}/users/{user_id}"

    snippet = f"{site_label}: {display_name}"
    if reputation:
        snippet += f" — rep {reputation:,}"
    if answer_count:
        snippet += f", {answer_count} answers"
    if gold or silver:
        snippet += f" ({gold}g {silver}s {bronze}b)"
    if location:
        snippet += f" / {location}"

    return Finding(
        kind="account", source=f"{site}_intel",
        title=f"{site_label}: {display_name}",
        url=link, snippet=snippet,
        evidence="api_response", tier=1,
        data={"class": "account", "platform": site, "value": h,
              "url": link, "display_name": display_name,
              "reputation": reputation, "answers": answer_count,
              "questions": question_count, "location": location,
              "user_id": user_id},
    )


async def _se_search(client: Client, seed: str, site: str, site_label: str, base_url: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(
            _SE_BASE,
            params={"inname": h, "site": site, "pagesize": "5",
                    "order": "desc", "sort": "reputation"},
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        items = d.get("items") or []
        if not items:
            return ModuleResult()
        exact = next(
            (u for u in items if u.get("display_name", "").lower() == h.lower()),
            None,
        )
        if exact is None:
            # Partial match
            exact = next(
                (u for u in items if h.lower() in u.get("display_name", "").lower()),
                None,
            )
        if exact is None:
            return ModuleResult()
        return ModuleResult(findings=[_build_finding(h, site, site_label, base_url, exact)])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 1. Stack Overflow (primary — full detail)
# ---------------------------------------------------------------------------
async def stackoverflow_deep2_intel(client: Client, seed: str) -> ModuleResult:
    """Stack Overflow JSON API — real reputation, badge counts, answer count, location."""
    h = _h(seed)
    try:
        r = await client.get(
            _SE_BASE,
            params={"inname": h, "site": "stackoverflow", "pagesize": "5",
                    "order": "desc", "sort": "reputation"},
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        items = d.get("items") or []
        if not items:
            return ModuleResult()
        exact = next((u for u in items if u.get("display_name", "").lower() == h.lower()), items[0])
        display_name = exact.get("display_name") or h
        reputation = exact.get("reputation") or 0
        badges = exact.get("badge_counts") or {}
        gold = badges.get("gold") or 0
        silver = badges.get("silver") or 0
        bronze = badges.get("bronze") or 0
        answer_count = exact.get("answer_count") or 0
        question_count = exact.get("question_count") or 0
        location = exact.get("location") or ""
        user_id = exact.get("user_id") or 0
        link = exact.get("link") or f"https://stackoverflow.com/users/{user_id}"
        snippet = f"Stack Overflow: {display_name}"
        if reputation:
            snippet += f" — rep {reputation:,}"
        if answer_count:
            snippet += f", {answer_count} answers"
        if gold or silver:
            snippet += f" ({gold}g/{silver}s/{bronze}b)"
        if location:
            snippet += f" / {location}"
        findings = [Finding(
            kind="account", source="stackoverflow_deep2_intel",
            title=f"Stack Overflow: {display_name}",
            url=link, snippet=snippet,
            evidence="api_response", tier=1,
            data={"class": "account", "platform": "stackoverflow", "value": h,
                  "url": link, "display_name": display_name,
                  "reputation": reputation, "answers": answer_count,
                  "questions": question_count, "location": location, "user_id": user_id},
        )]
        if location:
            findings.append(Finding(
                kind="identity", source="stackoverflow_deep2_intel",
                title=f"Stack Overflow location: {location}",
                url=link, snippet=f"Location from Stack Overflow: {location}",
                evidence="api_response", tier=2,
                data={"class": "geo", "value": location},
            ))
        return ModuleResult(findings=findings)
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. Stack Exchange meta
# ---------------------------------------------------------------------------
async def stackexchange_meta_intel(client: Client, seed: str) -> ModuleResult:
    """Stack Exchange meta — search by username."""
    return await _se_search(client, seed, "meta", "Meta Stack Exchange", "https://meta.stackexchange.com")


# ---------------------------------------------------------------------------
# 3. Super User
# ---------------------------------------------------------------------------
async def superuser_intel(client: Client, seed: str) -> ModuleResult:
    """Super User — search by username via SE API."""
    return await _se_search(client, seed, "superuser", "Super User", "https://superuser.com")


# ---------------------------------------------------------------------------
# 4. Server Fault
# ---------------------------------------------------------------------------
async def serverfault_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Server Fault — search by username via SE API."""
    return await _se_search(client, seed, "serverfault", "Server Fault", "https://serverfault.com")


# ---------------------------------------------------------------------------
# 5. Ask Ubuntu
# ---------------------------------------------------------------------------
async def askubuntu_intel(client: Client, seed: str) -> ModuleResult:
    """Ask Ubuntu — search by username via SE API."""
    return await _se_search(client, seed, "askubuntu", "Ask Ubuntu", "https://askubuntu.com")


# ---------------------------------------------------------------------------
# 6. Security Stack Exchange
# ---------------------------------------------------------------------------
async def security_stackexchange_intel(client: Client, seed: str) -> ModuleResult:
    """Security Stack Exchange — search by username via SE API."""
    return await _se_search(client, seed, "security", "Security Stack Exchange", "https://security.stackexchange.com")


# ---------------------------------------------------------------------------
# 7. MathOverflow
# ---------------------------------------------------------------------------
async def mathoverflow_intel(client: Client, seed: str) -> ModuleResult:
    """MathOverflow — search by username via SE API."""
    return await _se_search(client, seed, "mathoverflow", "MathOverflow", "https://mathoverflow.net")


# ---------------------------------------------------------------------------
# 8. DevOps Stack Exchange
# ---------------------------------------------------------------------------
async def devops_stackexchange_intel(client: Client, seed: str) -> ModuleResult:
    """DevOps Stack Exchange — search by username via SE API."""
    return await _se_search(client, seed, "devops", "DevOps Stack Exchange", "https://devops.stackexchange.com")


# ---------------------------------------------------------------------------
# 9. Apple Stack Exchange
# ---------------------------------------------------------------------------
async def apple_stackexchange_intel(client: Client, seed: str) -> ModuleResult:
    """Apple Stack Exchange — search by username via SE API."""
    return await _se_search(client, seed, "apple", "Apple Stack Exchange", "https://apple.stackexchange.com")


# ---------------------------------------------------------------------------
# 10. Android Enthusiasts
# ---------------------------------------------------------------------------
async def android_stackexchange_intel(client: Client, seed: str) -> ModuleResult:
    """Android Enthusiasts Stack Exchange — search by username via SE API."""
    return await _se_search(client, seed, "android", "Android Enthusiasts", "https://android.stackexchange.com")


# ---------------------------------------------------------------------------
# 11. Arqade (Gaming)
# ---------------------------------------------------------------------------
async def gaming_stackexchange_intel(client: Client, seed: str) -> ModuleResult:
    """Arqade (Gaming) Stack Exchange — search by username via SE API."""
    return await _se_search(client, seed, "gaming", "Arqade (Gaming)", "https://gaming.stackexchange.com")


# ---------------------------------------------------------------------------
# 12. Travel Stack Exchange
# ---------------------------------------------------------------------------
async def travel_stackexchange_intel(client: Client, seed: str) -> ModuleResult:
    """Travel Stack Exchange — search by username via SE API."""
    return await _se_search(client, seed, "travel", "Travel Stack Exchange", "https://travel.stackexchange.com")


# ---------------------------------------------------------------------------
# 13. Seasoned Advice (Cooking)
# ---------------------------------------------------------------------------
async def cooking_stackexchange_intel(client: Client, seed: str) -> ModuleResult:
    """Seasoned Advice (Cooking) Stack Exchange — search by username via SE API."""
    return await _se_search(client, seed, "cooking", "Seasoned Advice (Cooking)", "https://cooking.stackexchange.com")


# ---------------------------------------------------------------------------
# 14. Movies & TV
# ---------------------------------------------------------------------------
async def movies_stackexchange_intel(client: Client, seed: str) -> ModuleResult:
    """Movies & TV Stack Exchange — search by username via SE API."""
    return await _se_search(client, seed, "movies", "Movies & TV", "https://movies.stackexchange.com")


# ---------------------------------------------------------------------------
# 15. Network Engineering
# ---------------------------------------------------------------------------
async def networkengineering_stackexchange_intel(client: Client, seed: str) -> ModuleResult:
    """Network Engineering Stack Exchange — search by username via SE API."""
    return await _se_search(client, seed, "networkengineering", "Network Engineering", "https://networkengineering.stackexchange.com")
