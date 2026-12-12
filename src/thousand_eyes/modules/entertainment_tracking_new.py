"""Entertainment tracking platform arms — Goodreads, Letterboxd, Trakt.tv, SIMKL, MyAnimeList,
Tripadvisor.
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


async def goodreads(client: Client, seed: str) -> ModuleResult:
    """Goodreads user profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="goodreads: no handle")

    url = f"https://www.goodreads.com/user/show/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "goodreads" == title.lower():
            return ModuleResult()
        for suffix in [" (Goodreads Author)", " | Goodreads", " - Goodreads"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="goodreads",
            title=f"Goodreads: {handle}",
            url=url,
            snippet=f"Goodreads reader profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "goodreads",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def letterboxd(client: Client, seed: str) -> ModuleResult:
    """Letterboxd film diary profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="letterboxd: no handle")

    url = f"https://letterboxd.com/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        # Format: "{Name}'s films • Letterboxd" or "{Name} • Letterboxd"
        for suffix in ["'s films • Letterboxd", "'s films • Letterboxd", " • Letterboxd",
                       "• Letterboxd", "| Letterboxd"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="letterboxd",
            title=f"Letterboxd: {handle}",
            url=url,
            snippet=f"Letterboxd film diary: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "letterboxd",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def trakt_tv(client: Client, seed: str) -> ModuleResult:
    """Trakt.tv TV/movie tracking profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="trakt_tv: no handle")

    url = f"https://trakt.tv/users/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in ["'s Profile | Trakt", " | Trakt", " - Trakt"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="trakt_tv",
            title=f"Trakt.tv: {handle}",
            url=url,
            snippet=f"Trakt.tv media tracking profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "trakt_tv",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def simkl(client: Client, seed: str) -> ModuleResult:
    """SIMKL anime/TV/movie tracker profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="simkl: no handle")

    url = f"https://simkl.com/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "simkl" == title.lower():
            return ModuleResult()
        for suffix in [" - SIMKL", " | SIMKL"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="simkl",
            title=f"SIMKL: {handle}",
            url=url,
            snippet=f"SIMKL media tracker profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "simkl",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def myanimelist(client: Client, seed: str) -> ModuleResult:
    """MyAnimeList user profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="myanimelist: no handle")

    url = f"https://myanimelist.net/profile/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "invalid" in title.lower() or "not found" in title.lower():
            return ModuleResult()
        for suffix in ["'s Profile - MyAnimeList.net", " - MyAnimeList.net",
                       " | MyAnimeList.net"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="myanimelist",
            title=f"MyAnimeList: {handle}",
            url=url,
            snippet=f"MyAnimeList anime/manga profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "myanimelist",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def tripadvisor_profile(client: Client, seed: str) -> ModuleResult:
    """TripAdvisor member profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tripadvisor_profile: no handle")

    url = f"https://www.tripadvisor.com/members/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Tripadvisor", " - Tripadvisor"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tripadvisor_profile",
            title=f"TripAdvisor: {handle}",
            url=url,
            snippet=f"TripAdvisor reviewer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tripadvisor_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
