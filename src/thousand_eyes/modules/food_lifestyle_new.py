"""Food, lifestyle, and hobby platform arms — Yelp, OpenTable reviewer, TasteDive,
Untappd (beer), Vivino (wine), Letterboxd (food), Stache, AllRecipes, Yummly.

Passive lookup only — og:title or public JSON API checks.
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


async def yelp_deep(client: Client, seed: str) -> ModuleResult:
    """Yelp user profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="yelp_deep: no handle")

    url = f"https://www.yelp.com/user_details?userid={handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "yelp" == title.lower():
            return ModuleResult()
        for suffix in [" | Yelp", " - Yelp"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="yelp_deep",
            title=f"Yelp: {handle}",
            url=url,
            snippet=f"Yelp local reviewer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "yelp_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def untappd_deep(client: Client, seed: str) -> ModuleResult:
    """Untappd beer social network profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="untappd_deep: no handle")

    url = f"https://untappd.com/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "untappd" == title.lower():
            return ModuleResult()
        for suffix in [" on Untappd", " | Untappd", " - Untappd"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="untappd_deep",
            title=f"Untappd: {handle}",
            url=url,
            snippet=f"Untappd beer social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "untappd_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def vivino_deep(client: Client, seed: str) -> ModuleResult:
    """Vivino wine social profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="vivino_deep: no handle")

    url = f"https://www.vivino.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "vivino" == title.lower():
            return ModuleResult()
        for suffix in [" | Vivino", " - Vivino"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vivino_deep",
            title=f"Vivino: {handle}",
            url=url,
            snippet=f"Vivino wine social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vivino_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def ratebeer_deep(client: Client, seed: str) -> ModuleResult:
    """RateBeer user profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="ratebeer_deep: no handle")

    url = f"https://www.ratebeer.com/user/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - RateBeer", " | RateBeer"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ratebeer_deep",
            title=f"RateBeer: {handle}",
            url=url,
            snippet=f"RateBeer beer reviewer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ratebeer_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def strava_club(client: Client, seed: str) -> ModuleResult:
    """Strava club page — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="strava_club: no handle")

    url = f"https://www.strava.com/clubs/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Strava", " - Strava"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="strava_club",
            title=f"Strava Club: {handle}",
            url=url,
            snippet=f"Strava fitness club: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "strava_club",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
