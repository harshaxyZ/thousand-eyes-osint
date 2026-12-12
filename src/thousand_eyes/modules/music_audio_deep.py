"""Music and audio platform arm — Setlist.fm, Discogs, RateYourMusic,
MusicBrainz, AllMusic, Genius.

Music platforms expose real artist names, discographies, and fan profiles.
Discogs and MusicBrainz are particularly valuable for real identity correlation.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.I)
    return m.group(1).strip() if m else ""


async def setlist_fm(client: Client, seed: str) -> ModuleResult:
    """Setlist.fm: concert setlist tracker — user profile page check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="setlist_fm: no handle")

    url = f"https://www.setlist.fm/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - setlist.fm", " | setlist.fm", " – setlist.fm"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("setlist.fm", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="setlist_fm",
            title=f"Setlist.fm: {handle}",
            url=url,
            snippet=f"Setlist.fm concert tracker profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "setlist_fm",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def discogs_profile(client: Client, seed: str) -> ModuleResult:
    """Discogs: music marketplace and database — og:title exposes collector/seller name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="discogs_profile: no handle")

    url = f"https://www.discogs.com/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Discogs", " - Discogs"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("discogs", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="discogs_profile",
            title=f"Discogs: {handle}",
            url=url,
            snippet=f"Discogs music marketplace profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "discogs_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def rateyourmusic(client: Client, seed: str) -> ModuleResult:
    """RateYourMusic: music review and rating site — og:title exposes user name."""
    handle = seed.strip().lstrip("@").lower()
    if not handle:
        return ModuleResult(skipped="rateyourmusic: no handle")

    url = f"https://rateyourmusic.com/~{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | RateYourMusic", " - RateYourMusic"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("rateyourmusic", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rateyourmusic",
            title=f"RateYourMusic: {handle}",
            url=url,
            snippet=f"RateYourMusic music review profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rateyourmusic",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def musicbrainz_user(client: Client, seed: str) -> ModuleResult:
    """MusicBrainz: open music encyclopedia — og:title exposes editor name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="musicbrainz_user: no handle")

    url = f"https://musicbrainz.org/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" – MusicBrainz", " - MusicBrainz", " | MusicBrainz"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("musicbrainz", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="musicbrainz_user",
            title=f"MusicBrainz: {handle}",
            url=url,
            snippet=f"MusicBrainz open music database editor: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "musicbrainz_user",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def allmusic_artist(client: Client, seed: str) -> ModuleResult:
    """AllMusic: music database — artist page existence check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="allmusic_artist: no handle")

    url = f"https://www.allmusic.com/artist/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | AllMusic", " - AllMusic"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("allmusic", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="allmusic_artist",
            title=f"AllMusic: {handle}",
            url=url,
            snippet=f"AllMusic artist database entry: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "allmusic_artist",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def genius_user(client: Client, seed: str) -> ModuleResult:
    """Genius: song lyrics and annotations — og:title exposes user/artist name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="genius_user: no handle")

    url = f"https://genius.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" – Genius", " | Genius", " - Genius"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("genius", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="genius_user",
            title=f"Genius: {handle}",
            url=url,
            snippet=f"Genius lyrics/annotations profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "genius_user",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
