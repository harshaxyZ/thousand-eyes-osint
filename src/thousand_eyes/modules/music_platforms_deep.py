"""Deep music platform arms — Spotify, Last.fm, Apple Music, etc.

All passive — public APIs and profile pages only.
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def lastfm_deep(client: Client, seed: str) -> ModuleResult:
    try:
        """Last.fm music scrobbling profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://www.last.fm/user/{h}/library",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Try to get scrobble count + display name
        og_title = _strip(_og(r.text), "'s Library", " – Last.fm")
        if not og_title or og_title.lower() in ("last.fm", ""):
            # Fall back to profile page
            r2 = await client.get(f"https://www.last.fm/user/{h}", headers=_UA)
            if r2.status_code != 200:
                return ModuleResult()
            og_title = _strip(_og(r2.text), " | Last.fm", " – Last.fm")
            if not og_title:
                return ModuleResult()
        scrobble_m = re.search(r"([\d,]+)\s+scrobble", r.text, re.I)
        url = f"https://www.last.fm/user/{h}"
        snippet = f"Last.fm music profile: {og_title}"
        if scrobble_m:
            snippet += f" — {scrobble_m.group(1)} scrobbles"
        return ModuleResult(findings=[Finding(
            kind="account", source="lastfm_deep",
            title=f"Last.fm: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lastfm", "value": h,
                  "url": url, "display_name": og_title},
        )])
    except Exception:
        return ModuleResult()

async def spotify_profile_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Spotify public user profile lookup."""
        h = _h(seed)
        url = f"https://open.spotify.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Spotify", " - Spotify")
        if not title or title.lower() in ("spotify", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="spotify_profile_intel",
            title=f"Spotify: {h}",
            url=url,
            snippet=f"Spotify music profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "spotify", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def bandcamp_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bandcamp indie music artist profile."""
        h = _h(seed)
        url = f"https://{h}.bandcamp.com/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Bandcamp", " | Listen on Bandcamp")
        if not title or title.lower() in ("bandcamp", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bandcamp_intel",
            title=f"Bandcamp: {h}",
            url=url,
            snippet=f"Bandcamp music artist: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bandcamp", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def audiomack_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Audiomack music streaming artist profile."""
        h = _h(seed)
        url = f"https://audiomack.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Audiomack", " | Audiomack")
        if not title or title.lower() in ("audiomack", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="audiomack_intel",
            title=f"Audiomack: {h}",
            url=url,
            snippet=f"Audiomack music artist: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "audiomack", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def reverbnation_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ReverbNation independent musician profile."""
        h = _h(seed)
        url = f"https://www.reverbnation.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on ReverbNation", " | ReverbNation")
        if not title or title.lower() in ("reverbnation", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="reverbnation_intel",
            title=f"ReverbNation: {h}",
            url=url,
            snippet=f"ReverbNation musician: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "reverbnation", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def mixcloud_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Mixcloud DJ/radio profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.mixcloud.com/{h}/",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("username"):
            return ModuleResult()
        name = d.get("name") or d.get("username") or h
        username = d.get("username") or h
        followers = d.get("follower_count", 0)
        uploads = d.get("cloudcast_count", 0)
        url = d.get("url") or f"https://www.mixcloud.com/{username}/"
        snippet = f"Mixcloud DJ/radio: {name}"
        if uploads:
            snippet += f" — {uploads} mixes"
        if followers:
            snippet += f", {followers} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="mixcloud_intel",
            title=f"Mixcloud: {username}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mixcloud", "value": username,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def jamendo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Jamendo Creative Commons music platform artist profile."""
        h = _h(seed)
        url = f"https://www.jamendo.com/artist/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Jamendo Music", " | Jamendo")
        if not title or title.lower() in ("jamendo", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="jamendo_intel",
            title=f"Jamendo: {h}",
            url=url,
            snippet=f"Jamendo CC music artist: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "jamendo", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def genius_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Genius lyrics annotation community profile."""
        h = _h(seed)
        url = f"https://genius.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " – Genius", " | Genius")
        if not title or title.lower() in ("genius", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="genius_deep_intel",
            title=f"Genius: {h}",
            url=url,
            snippet=f"Genius lyrics contributor: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "genius", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

