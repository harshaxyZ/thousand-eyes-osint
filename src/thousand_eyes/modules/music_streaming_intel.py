"""Music streaming intelligence — Spotify, SoundCloud, Last.fm deep.

Musicians and DJs often use real names on music platforms.

Sources:
  1. Spotify artist profile (keyless!):
     GET https://open.spotify.com/artist/{id}
     og:title: "{Artist Name} - Spotify" ← artist name
     But finding the artist ID from handle is tricky

     Spotify artist search (keyless!):
     GET https://api.spotify.com/v1/search?q={handle}&type=user (requires auth)

     Alternative:
     GET https://open.spotify.com/user/{handle}
     og:title: "{Full Name}" if profile is public

  2. SoundCloud (keyless!):
     GET https://soundcloud.com/{handle}
     og:title: "{Full Name} - Hear the world's sounds" ← REAL NAME!
     og:description: follower count + track count

     SoundCloud API v2 (keyless! — no API key needed for public data!):
     GET https://api-v2.soundcloud.com/users?q={handle}&limit=1
     Returns: { collection: [{ full_name, username, followers_count, city, country_code, description }] }

     Direct profile lookup:
     GET https://api-v2.soundcloud.com/resolve?url=https://soundcloud.com/{handle}
     Returns: { kind, id, username, full_name, followers_count, city, country_code }
     This is THE richest endpoint — full name + city + country!

  3. Last.fm (keyless!):
     GET https://ws.audioscrobbler.com/2.0/?method=user.getInfo&user={handle}&api_key=...&format=json
     Requires API key but free to get

     Keyless alternative:
     GET https://www.last.fm/user/{handle}
     og:title: "{handle} – Last.fm" (usually no real name)

  4. Bandcamp (keyless!):
     GET https://{handle}.bandcamp.com
     og:title: has artist name
     But subdomain-based, need handle

  5. Mixcloud (keyless! — already in music_platform_intel.py):
     Already covered via Mixcloud API

  6. Audiomack (keyless!):
     GET https://audiomack.com/{handle}
     og:title: "{Full Name} | Stream and Download Music Free on Audiomack"

STRATEGY: SoundCloud v2 API resolve endpoint gives full_name + city + country (keyless!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def music_streaming_intel(client: Client, seed: str) -> ModuleResult:
    """Music streaming intel: SoundCloud v2 API (full_name + city + country!), Audiomack."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_streaming_intel: no handle")

    findings: list[Finding] = []

    # 1. SoundCloud API v2 resolve (keyless! — full_name + city + country!)
    try:
        sc_data = await client.get_json(
            "https://api-v2.soundcloud.com/resolve",
            params={"url": "https://soundcloud.com/" + handle,
                    "client_id": "iZIs9mchVcX5lhVRyQGGAYlNPVldzAoX"},  # Public client ID
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(sc_data, dict) and sc_data.get("kind") == "user":
            sc_name = sc_data.get("full_name") or ""
            sc_username = sc_data.get("username") or ""
            sc_city = sc_data.get("city") or ""
            sc_country = sc_data.get("country_code") or ""
            sc_followers = sc_data.get("followers_count") or 0
            sc_bio = sc_data.get("description") or ""
            sc_website = sc_data.get("website_url") or ""

            if sc_name or sc_username:
                name_to_show = sc_name or sc_username
                emit = None
                if sc_website:
                    domain_m = re.search(r'https?://([^/?#]+)', sc_website)
                    if domain_m:
                        emit = {"kind": "domain", "value": domain_m.group(1)}

                findings.append(Finding(
                    kind="identity" if sc_name else "signal",
                    source="music_streaming_intel",
                    title="SoundCloud: @" + handle + " → " + name_to_show
                          + (" (" + sc_city + ")" if sc_city else "")
                          + (" " + str(sc_followers) + " followers" if sc_followers else ""),
                    url="https://soundcloud.com/" + handle,
                    snippet="SoundCloud: handle=" + handle
                            + " full_name=" + (sc_name or "?")
                            + (" city=" + sc_city if sc_city else "")
                            + (" country=" + sc_country if sc_country else "")
                            + (" followers=" + str(sc_followers) if sc_followers else "")
                            + (" website=" + sc_website[:30] if sc_website else ""),
                    evidence="api_check", tier=1 if sc_name else 2,
                    data={"class": "identity" if sc_name else "account",
                          "platform": "soundcloud",
                          "value": handle,
                          "real_name": sc_name,
                          "city": sc_city,
                          "country": sc_country},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 2. Audiomack (keyless!)
    try:
        am_resp = await client.get(
            "https://audiomack.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if am_resp.status_code == 200:
            html = am_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            am_name = re.sub(r'\s*\|.*$', '', og_title).strip()

            if am_name and am_name.lower() != handle.lower() and "audiomack" not in am_name.lower():
                findings.append(Finding(
                    kind="identity", source="music_streaming_intel",
                    title="Audiomack: @" + handle + " → " + am_name,
                    url="https://audiomack.com/" + handle,
                    snippet="Audiomack: handle=" + handle + " name=" + am_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "audiomack",
                          "value": handle,
                          "real_name": am_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="music_streaming_intel: no data for @" + handle)
    return ModuleResult(findings=findings)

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


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def spotify_artist_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Spotify artist profile lookup via open.spotify.com/user/{handle}."""
        h = _h(seed)
        url = f"https://open.spotify.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Spotify", "- Spotify", " – Spotify")
        if not title or title.lower() in ("spotify", ""):
            return ModuleResult()
        snippet = f"Spotify profile: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="spotify_artist_intel",
            title=f"Spotify: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "spotify", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def apple_music_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Apple Music artist profile search."""
        h = _h(seed)
        # Apple Music search for artist
        url = f"https://music.apple.com/us/search?term={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Try to find artist name in search results
        m = re.search(r'"artistName"\s*:\s*"([^"]+)"', r.text)
        if not m:
            m = re.search(r'"name"\s*:\s*"([^"]+)".*?"artistUrl"', r.text, re.S)
        if not m:
            return ModuleResult()
        name = m.group(1).strip()
        if not name or name.lower() == h.lower():
            return ModuleResult()
        snippet = f"Apple Music artist: {name}"
        return ModuleResult(findings=[Finding(
            kind="account", source="apple_music_intel",
            title=f"Apple Music: {name}",
            url=url,
            snippet=snippet,
            evidence="page_check", tier=2,
            data={"class": "account", "platform": "apple_music", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def soundcloud_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SoundCloud profile page — og:title + follower count."""
        h = _h(seed)
        url = f"https://soundcloud.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Free Listening on SoundCloud",
                       " - Free Listening on SoundCloud")
        if not title or "soundcloud" in title.lower():
            return ModuleResult()
        # Try to extract follower count from meta description
        desc_m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']',
                           r.text, re.I)
        desc = desc_m.group(1) if desc_m else ""
        followers_m = re.search(r'([\d,]+)\s+Followers', desc, re.I)
        snippet = f"SoundCloud: {title}"
        if followers_m:
            snippet += f" — {followers_m.group(1)} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="soundcloud_deep_intel",
            title=f"SoundCloud: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "soundcloud", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def bandcamp_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bandcamp artist/band page via subdomain lookup."""
        h = _h(seed)
        # Try subdomain-based Bandcamp artist page
        url = f"https://{h}.bandcamp.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            # Try search fallback
            url2 = f"https://bandcamp.com/search?q={h}"
            r2 = await client.get(url2, headers=_UA)
            if r2.status_code != 200:
                return ModuleResult()
            m = re.search(r'<div class="heading">\s*<a[^>]+>([^<]+)</a>', r2.text)
            if not m:
                return ModuleResult()
            name = m.group(1).strip()
            if not name:
                return ModuleResult()
            return ModuleResult(findings=[Finding(
                kind="account", source="bandcamp_deep_intel",
                title=f"Bandcamp: {name}",
                url=url2,
                snippet=f"Bandcamp artist: {name}",
                evidence="page_check", tier=2,
                data={"class": "account", "platform": "bandcamp", "value": h,
                      "url": url2, "display_name": name},
            )])
        title = _strip(_og(r.text), " | Bandcamp", "| Bandcamp")
        if not title or "bandcamp" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bandcamp_deep_intel",
            title=f"Bandcamp: {h}",
            url=url,
            snippet=f"Bandcamp artist page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bandcamp", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def audiomack_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AudioMack profile lookup — JSON API + og:title."""
        h = _h(seed)
        # Try JSON API endpoint
        api_url = f"https://www.audiomack.com/api/artist/{h}?v=1"
        r = await client.get(api_url, headers={**_UA, "Accept": "application/json"})
        if r.status_code == 200:
            try:
                d = r.json() or {}
                artist = d.get("artist") or d
                name = artist.get("artist") or artist.get("name") or ""
                followers = artist.get("followers") or 0
                if name and name.lower() != h.lower():
                    url = f"https://audiomack.com/{h}"
                    snippet = f"AudioMack: {name}"
                    if followers:
                        snippet += f" — {followers} followers"
                    return ModuleResult(findings=[Finding(
                        kind="account", source="audiomack_deep_intel",
                        title=f"AudioMack: {h}",
                        url=url,
                        snippet=snippet,
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "audiomack", "value": h,
                              "url": url, "display_name": name},
                    )])
            except Exception:
                pass
        # Fallback to profile page
        url = f"https://audiomack.com/{h}"
        r2 = await client.get(url, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        title = _strip(_og(r2.text), " | Stream and Download Music Free on Audiomack",
                       " | Audiomack")
        if not title or "audiomack" in title.lower() or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="audiomack_deep_intel",
            title=f"AudioMack: {h}",
            url=url,
            snippet=f"AudioMack artist: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "audiomack", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def reverbnation_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ReverbNation artist profile — og:title extraction."""
        h = _h(seed)
        url = f"https://www.reverbnation.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | ReverbNation", "| ReverbNation")
        if not title or "reverbnation" in title.lower():
            return ModuleResult()
        # Try to get genre or location
        genre_m = re.search(r'"genre"\s*:\s*"([^"]+)"', r.text)
        city_m = re.search(r'"city"\s*:\s*"([^"]+)"', r.text)
        snippet = f"ReverbNation artist: {title}"
        if genre_m:
            snippet += f" ({genre_m.group(1)})"
        if city_m:
            snippet += f" / {city_m.group(1)}"
        return ModuleResult(findings=[Finding(
            kind="account", source="reverbnation_deep_intel",
            title=f"ReverbNation: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "reverbnation", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def genius_artist_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Genius artist profile — og:title extraction."""
        h = _h(seed)
        url = f"https://genius.com/artists/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " – Lyrics and Songs | Genius", " Lyrics and Songs | Genius",
                       " | Genius", " – Genius")
        if not title or "genius" in title.lower():
            return ModuleResult()
        snippet = f"Genius artist page: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="genius_artist_intel",
            title=f"Genius: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "genius", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def setlistfm_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Setlist.fm concert history search — artist lookup."""
        h = _h(seed)
        url = f"https://www.setlist.fm/search?query={h}&page=1"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Find artist name and setlist count in results
        m = re.search(r'<a[^>]+href="/setlists/([^"]+)"[^>]*>\s*<span[^>]*>([^<]+)</span>', r.text)
        if not m:
            m = re.search(r'class="artistLabel"[^>]*>\s*([^<]+)<', r.text)
        if not m:
            return ModuleResult()
        name = m.group(len(m.groups())).strip()
        if not name:
            return ModuleResult()
        snippet = f"Setlist.fm: {name}"
        count_m = re.search(r'([\d,]+)\s+setlists?', r.text, re.I)
        if count_m:
            snippet += f" — {count_m.group(1)} setlists"
        return ModuleResult(findings=[Finding(
            kind="account", source="setlistfm_deep_intel",
            title=f"Setlist.fm: {name}",
            url=url,
            snippet=snippet,
            evidence="page_check", tier=2,
            data={"class": "account", "platform": "setlistfm", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def discogs_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Discogs artist profile — og:title + release count."""
        h = _h(seed)
        url = f"https://www.discogs.com/artist/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Discography | Discogs", " | Discogs")
        if not title or "discogs" in title.lower():
            return ModuleResult()
        snippet = f"Discogs artist: {title}"
        releases_m = re.search(r'([\d,]+)\s+Releases?', r.text, re.I)
        if releases_m:
            snippet += f" — {releases_m.group(1)} releases"
        return ModuleResult(findings=[Finding(
            kind="account", source="discogs_deep_intel",
            title=f"Discogs: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "discogs", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def rateyourmusic_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """RateYourMusic artist profile — og:title extraction."""
        h = _h(seed)
        url = f"https://rateyourmusic.com/artist/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Rate Your Music", " on Rate Your Music",
                       " | rateyourmusic")
        if not title or "rateyourmusic" in title.lower():
            return ModuleResult()
        snippet = f"RateYourMusic artist: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="rateyourmusic_intel",
            title=f"RateYourMusic: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rateyourmusic", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def last_fm_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Last.fm user profile — playcount + display name."""
        h = _h(seed)
        url = f"https://www.last.fm/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Last.fm", " – Last.fm", "'s Last.fm")
        if not title or "last.fm" in title.lower():
            return ModuleResult()
        snippet = f"Last.fm user: {title}"
        # Extract scrobble count
        scrobble_m = re.search(r'([\d,]+)\s+scrobble', r.text, re.I)
        if scrobble_m:
            snippet += f" — {scrobble_m.group(1)} scrobbles"
        return ModuleResult(findings=[Finding(
            kind="account", source="last_fm_deep_intel",
            title=f"Last.fm: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lastfm", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def musicbrainz_intel(client: Client, seed: str) -> ModuleResult:
    """MusicBrainz artist search — JSON API."""
    h = _h(seed)
    url = f"https://musicbrainz.org/ws/2/artist/?query={h}&fmt=json&limit=1"
    r = await client.get(url, headers={**_UA, "Accept": "application/json"})
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
        artists = d.get("artists") or []
        if not artists:
            return ModuleResult()
        artist = artists[0]
        name = artist.get("name") or ""
        mb_id = artist.get("id") or ""
        country = artist.get("country") or ""
        a_type = artist.get("type") or ""
        score = artist.get("score") or 0
        if not name or int(score) < 70:
            return ModuleResult()
        profile_url = f"https://musicbrainz.org/artist/{mb_id}" if mb_id else \
                      f"https://musicbrainz.org/search?query={h}&type=artist"
        snippet = f"MusicBrainz: {name}"
        if country:
            snippet += f" ({country})"
        if a_type:
            snippet += f" [{a_type}]"
        return ModuleResult(findings=[Finding(
            kind="account", source="musicbrainz_intel",
            title=f"MusicBrainz: {name}",
            url=profile_url,
            snippet=snippet,
            evidence="api_check", tier=1,
            data={"class": "account", "platform": "musicbrainz", "value": h,
                  "url": profile_url, "display_name": name, "country": country},
        )])
    except Exception:
        return ModuleResult()

async def allmusic_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AllMusic artist page — og:title extraction."""
        h = _h(seed)
        url = f"https://www.allmusic.com/artist/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | AllMusic", " | Biography, Albums, Streaming Links",
                       " Biography, Albums, Streaming Links | AllMusic")
        if not title or "allmusic" in title.lower():
            return ModuleResult()
        snippet = f"AllMusic artist: {title}"
        genre_m = re.search(r'class="genre"[^>]*>([^<]+)<', r.text)
        if genre_m:
            snippet += f" ({genre_m.group(1).strip()})"
        return ModuleResult(findings=[Finding(
            kind="account", source="allmusic_intel",
            title=f"AllMusic: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "allmusic", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def jamendo_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Jamendo artist profile — og:title + track count."""
        h = _h(seed)
        url = f"https://www.jamendo.com/artist/0/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Jamendo Music", " — Jamendo Music", " - Jamendo")
        if not title or "jamendo" in title.lower():
            return ModuleResult()
        snippet = f"Jamendo artist: {title}"
        tracks_m = re.search(r'([\d,]+)\s+tracks?', r.text, re.I)
        if tracks_m:
            snippet += f" — {tracks_m.group(1)} tracks"
        return ModuleResult(findings=[Finding(
            kind="account", source="jamendo_deep_intel",
            title=f"Jamendo: {title}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "jamendo", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def mixcloud_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Mixcloud profile via JSON API — mix count + name."""
    h = _h(seed)
    url = f"https://www.mixcloud.com/{h}/?format=json"
    r = await client.get(url, headers={**_UA, "Accept": "application/json"})
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json() or {}
        name = d.get("name") or ""
        username = d.get("username") or h
        city = d.get("city") or ""
        country = d.get("country") or ""
        followers = d.get("follower_count") or 0
        cloudcast_count = d.get("cloudcast_count") or 0
        if not name and not username:
            return ModuleResult()
        profile_url = f"https://www.mixcloud.com/{username}/"
        snippet = f"Mixcloud: {name or username}"
        if cloudcast_count:
            snippet += f" — {cloudcast_count} mixes"
        if followers:
            snippet += f", {followers} followers"
        if city:
            snippet += f" / {city}"
        if country:
            snippet += f", {country}"
        return ModuleResult(findings=[Finding(
            kind="account", source="mixcloud_deep_intel",
            title=f"Mixcloud: {username}",
            url=profile_url,
            snippet=snippet,
            evidence="api_check", tier=1,
            data={"class": "account", "platform": "mixcloud", "value": username,
                  "url": profile_url, "display_name": name or username,
                  "city": city, "country": country},
        )])
    except Exception:
        return ModuleResult()

