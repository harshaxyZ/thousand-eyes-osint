"""Music and audio platform arms — SoundCloud deep, Audiomack, Jamendo, MuseScore, BandLab."""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_OG_TITLE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', re.I)
_OG_TITLE2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', re.I)


def _og(text: str) -> str:
    m = _OG_TITLE.search(text) or _OG_TITLE2.search(text)
    return m.group(1).strip() if m else ""


async def soundcloud_deep(client: Client, seed: str) -> ModuleResult:
    """SoundCloud user profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="soundcloud_deep: no handle")

    url = f"https://soundcloud.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Listen on SoundCloud", " | SoundCloud", " - SoundCloud"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="soundcloud_deep",
            title=f"SoundCloud: {handle}",
            url=url,
            snippet=f"SoundCloud music profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "soundcloud_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def audiomack(client: Client, seed: str) -> ModuleResult:
    """Audiomack music profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="audiomack: no handle")

    url = f"https://audiomack.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" on Audiomack", " | Audiomack", " - Audiomack"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="audiomack",
            title=f"Audiomack: {handle}",
            url=url,
            snippet=f"Audiomack artist profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "audiomack",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def jamendo(client: Client, seed: str) -> ModuleResult:
    """Jamendo music artist profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="jamendo: no handle")

    url = f"https://www.jamendo.com/artist/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" on Jamendo Music", " | Jamendo", " - Jamendo"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="jamendo",
            title=f"Jamendo: {handle}",
            url=url,
            snippet=f"Jamendo music artist: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "jamendo",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def musescore(client: Client, seed: str) -> ModuleResult:
    """MuseScore sheet music user profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="musescore: no handle")

    url = f"https://musescore.com/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | MuseScore.com", " - MuseScore"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="musescore",
            title=f"MuseScore: {handle}",
            url=url,
            snippet=f"MuseScore sheet music profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "musescore",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def bandlab(client: Client, seed: str) -> ModuleResult:
    """BandLab music collaboration profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="bandlab: no handle")

    url = f"https://www.bandlab.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | BandLab", " - BandLab"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bandlab",
            title=f"BandLab: {handle}",
            url=url,
            snippet=f"BandLab music collaboration profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bandlab",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
