"""Music, audio, podcasting, and music production platform arms."""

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
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def bandcamp_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bandcamp artist/label page."""
        h = _h(seed)
        r = await client.get(f"https://{h}.bandcamp.com", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Bandcamp", " | Free Listening on Bandcamp")
        if not og:
            return ModuleResult()
        url = f"https://{h}.bandcamp.com"
        return ModuleResult(findings=[Finding(
            kind="account", source="bandcamp_deep_intel",
            title=f"Bandcamp: {og}",
            url=url, snippet=f"Bandcamp music: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bandcamp", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def reverbnation_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ReverbNation music profile."""
        h = _h(seed)
        r = await client.get(f"https://www.reverbnation.com/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on ReverbNation", " | ReverbNation")
        if not og:
            return ModuleResult()
        url = f"https://www.reverbnation.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="reverbnation_intel",
            title=f"ReverbNation: {og}",
            url=url, snippet=f"ReverbNation: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "reverbnation", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def audiomack_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Audiomack artist page."""
        h = _h(seed)
        r = await client.get(f"https://audiomack.com/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Audiomack", " on Audiomack")
        if not og:
            return ModuleResult()
        url = f"https://audiomack.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="audiomack_intel",
            title=f"Audiomack: {og}",
            url=url, snippet=f"Audiomack: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "audiomack", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def soundclick_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SoundClick music community."""
        h = _h(seed)
        r = await client.get(f"https://www.soundclick.com/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | SoundClick", " - SoundClick")
        if not og:
            return ModuleResult()
        url = f"https://www.soundclick.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="soundclick_intel",
            title=f"SoundClick: {og}",
            url=url, snippet=f"SoundClick: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "soundclick", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def last_fm_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Last.fm user profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://www.last.fm/user/{h}",
            headers={"Accept": "text/html", **_UA}
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " – Last.fm", " | Last.fm")
        if not og:
            return ModuleResult()
        # Try to extract scrobble count
        scrobbles = ""
        m = re.search(r'(\d[\d,]+)\s*scrobbles', r.text, re.I)
        if m:
            scrobbles = m.group(1)
        url = f"https://www.last.fm/user/{h}"
        snippet = f"Last.fm: {og}"
        if scrobbles:
            snippet += f" — {scrobbles} scrobbles"
        return ModuleResult(findings=[Finding(
            kind="account", source="last_fm_deep_intel",
            title=f"Last.fm: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lastfm", "value": h,
                  "url": url, "display_name": og, "scrobbles": scrobbles},
        )])
    except Exception:
        return ModuleResult()

async def genius_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Genius lyrics contributor profile."""
        h = _h(seed)
        r = await client.get(f"https://genius.com/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " – Genius", " | Genius")
        if not og:
            return ModuleResult()
        url = f"https://genius.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="genius_intel",
            title=f"Genius: {og}",
            url=url, snippet=f"Genius lyrics: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "genius", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def musixmatch_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Musixmatch lyrics contributor."""
        h = _h(seed)
        r = await client.get(f"https://www.musixmatch.com/profile/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Musixmatch", " - Musixmatch")
        if not og:
            return ModuleResult()
        url = f"https://www.musixmatch.com/profile/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="musixmatch_intel",
            title=f"Musixmatch: {og}",
            url=url, snippet=f"Musixmatch: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "musixmatch", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def setlist_fm_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Setlist.fm concert history user."""
        h = _h(seed)
        r = await client.get(f"https://www.setlist.fm/user/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " at setlist.fm", " | setlist.fm")
        if not og:
            return ModuleResult()
        url = f"https://www.setlist.fm/user/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="setlist_fm_intel",
            title=f"Setlist.fm: {og}",
            url=url, snippet=f"Setlist.fm concert tracker: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "setlist_fm", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def discogs_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Discogs vinyl collector/seller profile."""
        h = _h(seed)
        r = await client.get(f"https://www.discogs.com/user/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Discogs", " - Discogs")
        if not og:
            return ModuleResult()
        url = f"https://www.discogs.com/user/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="discogs_intel",
            title=f"Discogs: {og}",
            url=url, snippet=f"Discogs: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "discogs", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def rateyourmusic_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """RateYourMusic music reviews profile."""
        h = _h(seed)
        r = await client.get(f"https://rateyourmusic.com/~{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | RateYourMusic", " – RateYourMusic")
        if not og:
            return ModuleResult()
        url = f"https://rateyourmusic.com/~{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="rateyourmusic_intel",
            title=f"RateYourMusic: {og}",
            url=url, snippet=f"RateYourMusic: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rateyourmusic", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def soundtrap_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Soundtrap online DAW creator."""
        h = _h(seed)
        r = await client.get(f"https://www.soundtrap.com/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Soundtrap", " - Soundtrap")
        if not og:
            return ModuleResult()
        url = f"https://www.soundtrap.com/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="soundtrap_intel",
            title=f"Soundtrap: {og}",
            url=url, snippet=f"Soundtrap music: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "soundtrap", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def splice_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Splice sample/producer community."""
        h = _h(seed)
        r = await client.get(f"https://splice.com/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Splice", " - Splice")
        if not og:
            return ModuleResult()
        url = f"https://splice.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="splice_intel",
            title=f"Splice: {og}",
            url=url, snippet=f"Splice music producer: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "splice", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def looperman_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Looperman loop sharing community."""
        h = _h(seed)
        r = await client.get(f"https://www.looperman.com/users/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Looperman.com", " - Looperman")
        if not og:
            return ModuleResult()
        url = f"https://www.looperman.com/users/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="looperman_intel",
            title=f"Looperman: {og}",
            url=url, snippet=f"Looperman: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "looperman", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def gigsalad_music_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GigSalad musician/entertainer profile."""
        h = _h(seed)
        r = await client.get(f"https://www.gigsalad.com/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | GigSalad", " - GigSalad")
        if not og:
            return ModuleResult()
        url = f"https://www.gigsalad.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="gigsalad_music_intel",
            title=f"GigSalad: {og}",
            url=url, snippet=f"GigSalad musician: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gigsalad", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def podbean_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Podbean podcast host profile."""
        h = _h(seed)
        r = await client.get(f"https://{h}.podbean.com", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Podbean", " - Podbean")
        if not og:
            return ModuleResult()
        url = f"https://{h}.podbean.com"
        return ModuleResult(findings=[Finding(
            kind="account", source="podbean_intel",
            title=f"Podbean: {og}",
            url=url, snippet=f"Podbean podcast: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "podbean", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

