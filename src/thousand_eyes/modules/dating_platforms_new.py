"""Dating and relationship platform arms — OkCupid, Coffee Meets Bagel, Hinge, Bumble BFF,
Zoosk public profiles. Passive lookup only — no login probes, no form submission.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_OG_TITLE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', re.I)
_OG_TITLE2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', re.I)


def _og(text: str) -> str:
    m = _OG_TITLE.search(text) or _OG_TITLE2.search(text)
    return m.group(1).strip() if m else ""


async def okcupid_deep(client: Client, seed: str) -> ModuleResult:
    """OkCupid public profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="okcupid_deep: no handle")

    url = f"https://www.okcupid.com/profile/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "okcupid" == title.lower():
            return ModuleResult()
        for suffix in [" | OkCupid", " - OkCupid"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="okcupid_deep",
            title=f"OkCupid: {handle}",
            url=url,
            snippet=f"OkCupid dating profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "okcupid_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def zoosk_deep(client: Client, seed: str) -> ModuleResult:
    """Zoosk public member search — passive lookup only."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="zoosk_deep: no handle")

    url = f"https://www.zoosk.com/personals/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "zoosk" == title.lower():
            return ModuleResult()
        for suffix in [" | Zoosk", " - Zoosk"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zoosk_deep",
            title=f"Zoosk: {handle}",
            url=url,
            snippet=f"Zoosk dating profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zoosk_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def plenty_of_fish(client: Client, seed: str) -> ModuleResult:
    """PlentyOfFish (POF) profile — passive lookup only."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="plenty_of_fish: no handle")

    url = f"https://www.pof.com/viewprofile.aspx?profile_id={handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Plenty of Fish", " - POF"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="plenty_of_fish",
            title=f"POF: {handle}",
            url=url,
            snippet=f"PlentyOfFish dating profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "plenty_of_fish",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def match_deep(client: Client, seed: str) -> ModuleResult:
    """Match.com public profile lookup — passive og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="match_deep: no handle")

    url = f"https://www.match.com/profile/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "match" == title.lower():
            return ModuleResult()
        for suffix in [" | Match", " - Match.com"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="match_deep",
            title=f"Match.com: {handle}",
            url=url,
            snippet=f"Match.com dating profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "match_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
