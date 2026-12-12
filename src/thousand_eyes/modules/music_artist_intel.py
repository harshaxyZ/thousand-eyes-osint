"""Music artist platform intelligence — 15 arms.

Covers Deezer (JSON API w/ fan+album counts), Mixcloud (JSON API),
Apple Music iTunes search, Spotify oEmbed, SoundCloud oEmbed,
Beatport, Resident Advisor, Traxsource, BandLab and more.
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
        html,
        re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. spotify_artist_deep_intel  — Spotify oEmbed JSON
# ---------------------------------------------------------------------------
async def spotify_artist_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://open.spotify.com/oembed?url=https://open.spotify.com/artist/{h}&format=json",
            headers={"Accept": "application/json"},
        )
        if r.status_code == 200:
            d = r.json() or {}
            title = d.get("title") or h
            url = f"https://open.spotify.com/artist/{h}"
            snippet = f"Spotify Artist: {title}"
            findings.append(Finding(
                kind="account", source="spotify_artist_deep_intel",
                title=f"Spotify Artist: {title}",
                url=url, snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "spotify", "value": h, "url": url,
                      "display_name": title},
            ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 2. apple_music_artist_intel  — Apple Music iTunes JSON search
# ---------------------------------------------------------------------------
async def apple_music_artist_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://itunes.apple.com/search?term={h}&entity=musicArtist&limit=5",
            headers={"Accept": "application/json"},
        )
        if r.status_code == 200:
            d = r.json() or {}
            results = d.get("results") or []
            if results:
                artist = results[0]
                name = artist.get("artistName") or h
                artist_url = artist.get("artistLinkUrl") or ""
                genre = artist.get("primaryGenreName") or ""
                snippet = f"Apple Music: {name}"
                if genre:
                    snippet += f" ({genre})"
                findings.append(Finding(
                    kind="account", source="apple_music_artist_intel",
                    title=f"Apple Music: {name}",
                    url=artist_url or f"https://music.apple.com/search?term={h}",
                    snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "apple_music", "value": h,
                          "url": artist_url, "display_name": name, "genre": genre},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 3. youtube_music_intel  — YouTube Music channel
# ---------------------------------------------------------------------------
async def youtube_music_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        url = f"https://music.youtube.com/channel/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - YouTube Music", " | YouTube Music")
            if title:
                findings.append(Finding(
                    kind="account", source="youtube_music_intel",
                    title=f"YouTube Music: {title}",
                    url=url, snippet=f"YouTube Music: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "youtube_music", "value": h,
                          "url": url, "display_name": title},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 4. soundcloud_deep_intel  — SoundCloud oEmbed JSON
# ---------------------------------------------------------------------------
async def soundcloud_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://soundcloud.com/oembed?url=https://soundcloud.com/{h}&format=json",
            headers={"Accept": "application/json"},
        )
        if r.status_code == 200:
            d = r.json() or {}
            author_name = d.get("author_name") or h
            author_url = d.get("author_url") or f"https://soundcloud.com/{h}"
            findings.append(Finding(
                kind="account", source="soundcloud_deep_intel",
                title=f"SoundCloud: {author_name}",
                url=author_url,
                snippet=f"SoundCloud: {author_name} ({author_url})",
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "soundcloud", "value": h,
                      "url": author_url, "display_name": author_name},
            ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 5. tidal_intel  — TIDAL artist page
# ---------------------------------------------------------------------------
async def tidal_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        url = f"https://tidal.com/browse/artist/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | TIDAL", " - TIDAL")
            if title:
                findings.append(Finding(
                    kind="account", source="tidal_intel",
                    title=f"TIDAL: {title}",
                    url=url, snippet=f"TIDAL: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "tidal", "value": h,
                          "url": url, "display_name": title},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 6. amazon_music_intel  — Amazon Music artist page
# ---------------------------------------------------------------------------
async def amazon_music_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        url = f"https://music.amazon.com/artists/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Amazon Music", " - Amazon Music")
            if title:
                findings.append(Finding(
                    kind="account", source="amazon_music_intel",
                    title=f"Amazon Music: {title}",
                    url=url, snippet=f"Amazon Music: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "amazon_music", "value": h,
                          "url": url, "display_name": title},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 7. pandora_intel  — Pandora artist page
# ---------------------------------------------------------------------------
async def pandora_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        url = f"https://www.pandora.com/artist/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Pandora", " - Pandora")
            if title:
                findings.append(Finding(
                    kind="account", source="pandora_intel",
                    title=f"Pandora: {title}",
                    url=url, snippet=f"Pandora: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "pandora", "value": h,
                          "url": url, "display_name": title},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 8. napster_intel  — Napster artist page
# ---------------------------------------------------------------------------
async def napster_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        url = f"https://app.napster.com/artist/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Napster", " - Napster", " on Napster")
            if title:
                findings.append(Finding(
                    kind="account", source="napster_intel",
                    title=f"Napster: {title}",
                    url=url, snippet=f"Napster: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "napster", "value": h,
                          "url": url, "display_name": title},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 9. deezer_intel  — Deezer JSON API (fan count + album count)
# ---------------------------------------------------------------------------
async def deezer_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        # Try numeric ID first if seed looks like a number
        if h.isdigit():
            r = await client.get(
                f"https://api.deezer.com/artist/{h}",
                headers={"Accept": "application/json"},
            )
        else:
            # Search by name
            r = await client.get(
                f"https://api.deezer.com/search/artist?q={h}&limit=5",
                headers={"Accept": "application/json"},
            )
            if r.status_code == 200:
                d = r.json() or {}
                data = d.get("data") or []
                if data:
                    artist_id = data[0].get("id") or 0
                    r = await client.get(
                        f"https://api.deezer.com/artist/{artist_id}",
                        headers={"Accept": "application/json"},
                    )
        if r.status_code == 200:
            d = r.json() or {}
            if not d.get("error"):
                name = d.get("name") or h
                fans = d.get("nb_fan") or 0
                albums = d.get("nb_album") or 0
                link = d.get("link") or f"https://www.deezer.com/artist/{d.get('id', h)}"
                snippet = f"Deezer: {name}"
                if fans:
                    snippet += f" — {fans:,} fans"
                if albums:
                    snippet += f", {albums} albums"
                findings.append(Finding(
                    kind="account", source="deezer_intel",
                    title=f"Deezer: {name}",
                    url=link, snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "deezer", "value": h,
                          "url": link, "display_name": name, "fans": fans, "albums": albums},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 10. audiomack_deep_intel  — AudioMack og:title
# ---------------------------------------------------------------------------
async def audiomack_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        url = f"https://audiomack.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Audiomack", " - Audiomack", " on Audiomack")
            if title:
                findings.append(Finding(
                    kind="account", source="audiomack_deep_intel",
                    title=f"AudioMack: {title}",
                    url=url, snippet=f"AudioMack: {title} (@{h})",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "audiomack", "value": h,
                          "url": url, "display_name": title},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 11. beatport_intel  — Beatport DJ og:title
# ---------------------------------------------------------------------------
async def beatport_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        url = f"https://www.beatport.com/artist/{h}/0"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Beatport", " - Beatport", " on Beatport")
            if title:
                findings.append(Finding(
                    kind="account", source="beatport_intel",
                    title=f"Beatport: {title}",
                    url=url, snippet=f"Beatport: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "beatport", "value": h,
                          "url": url, "display_name": title},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 12. traxsource_intel  — Traxsource artist og:title
# ---------------------------------------------------------------------------
async def traxsource_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        url = f"https://www.traxsource.com/artist/{h}/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Traxsource", " - Traxsource", " on Traxsource")
            if title:
                findings.append(Finding(
                    kind="account", source="traxsource_intel",
                    title=f"Traxsource: {title}",
                    url=url, snippet=f"Traxsource: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "traxsource", "value": h,
                          "url": url, "display_name": title},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 13. resident_advisor_intel  — Resident Advisor DJ og:title + follower count
# ---------------------------------------------------------------------------
async def resident_advisor_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        url = f"https://ra.co/dj/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Resident Advisor", " - Resident Advisor")
            if title:
                followers = ""
                fc_m = re.search(r'([\d,]+)\s+follow', r.text, re.I)
                if fc_m:
                    followers = fc_m.group(1)
                snippet = f"Resident Advisor: {title}"
                if followers:
                    snippet += f" — {followers} followers"
                findings.append(Finding(
                    kind="account", source="resident_advisor_intel",
                    title=f"Resident Advisor: {title}",
                    url=url, snippet=snippet,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "resident_advisor", "value": h,
                          "url": url, "display_name": title},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 14. mixcloud_deep_intel  — Mixcloud JSON API (follower + listen count)
# ---------------------------------------------------------------------------
async def mixcloud_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://api.mixcloud.com/{h}/?format=json",
            headers={"Accept": "application/json"},
        )
        if r.status_code == 200:
            d = r.json() or {}
            if d.get("username"):
                name = d.get("name") or h
                followers = d.get("follower_count") or 0
                listen_count = d.get("listen_count") or 0
                city = d.get("city") or ""
                country = d.get("country") or ""
                url = d.get("url") or f"https://www.mixcloud.com/{h}/"
                snippet = f"Mixcloud: {name}"
                if followers:
                    snippet += f" — {followers:,} followers"
                if listen_count:
                    snippet += f", {listen_count:,} listens"
                if city or country:
                    loc = ", ".join(p for p in [city, country] if p)
                    snippet += f" [{loc}]"
                findings.append(Finding(
                    kind="account", source="mixcloud_deep_intel",
                    title=f"Mixcloud: {name}",
                    url=url, snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "mixcloud", "value": h,
                          "url": url, "display_name": name,
                          "followers": followers, "listen_count": listen_count},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 15. bandlab_intel  — BandLab music og:title
# ---------------------------------------------------------------------------
async def bandlab_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    findings: list[Finding] = []
    try:
        url = f"https://www.bandlab.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | BandLab", " - BandLab", " on BandLab")
            if title:
                followers = ""
                fc_m = re.search(r'([\d,]+)\s+follow', r.text, re.I)
                if fc_m:
                    followers = fc_m.group(1)
                snippet = f"BandLab: {title} (@{h})"
                if followers:
                    snippet += f" — {followers} followers"
                findings.append(Finding(
                    kind="account", source="bandlab_intel",
                    title=f"BandLab: {title}",
                    url=url, snippet=snippet,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "bandlab", "value": h,
                          "url": url, "display_name": title},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)
