"""Music intelligence — Spotify, SoundCloud, Bandcamp, Last.fm, MusicBrainz.

Music platforms are surprisingly good for OSINT:

  1. Spotify public profile (keyless!):
     GET https://open.spotify.com/user/{handle}
     og:title: "Full Name | Spotify"
     og:description: "N Public Playlists"
     The /user/{handle} endpoint reveals:
     - Display name (can be real name!)
     - Public playlists (playlist names reveal interests/mood)
     - Followers on Spotify

  2. SoundCloud profile:
     GET https://soundcloud.com/{handle}
     og:title: "Full Name | Stream on SoundCloud"
     og:description: "artist/tracks info"

  3. Last.fm profile (keyless!):
     GET https://www.last.fm/user/{handle}
     og:title: "{handle} – Last.fm"
     Returns: scrobble count, country, real name!
     GET https://ws.audioscrobbler.com/2.0/?method=user.getinfo&user={handle}&api_key=...
     (API key required for full data)

     KEYLESS: og:description = "Real Name | N,NNN scrobbles | Country"
     The page contains: real name, country, registered since date!

  4. Bandcamp:
     GET https://{handle}.bandcamp.com
     og:title: "{Full Name} | Bandcamp"
     og:description: artist bio

  5. Apple Music (no keyless API)

  6. Deezer:
     GET https://www.deezer.com/en/profile/{user_id}
     (Requires numeric ID)

  7. MusicBrainz (artist database):
     GET https://musicbrainz.org/ws/2/artist/?query=artist:{name}&fmt=json
     Returns: artist info, real name, area (country!), type, life span!

  8. Genius.com:
     GET https://genius.com/artists/{handle}
     og:title: "Full Name – Genius"
     Returns: artist profile, links

  9. Discogs:
     GET https://www.discogs.com/artist/{id}
     Vinyl collector profiles → often has real name

  10. Audiomack:
      GET https://audiomack.com/{handle}
      og:title

STRATEGY: Last.fm (real name + country!), Spotify (display name), SoundCloud
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def music_intel(client: Client, seed: str) -> ModuleResult:
    """Music intel: Last.fm (real name + country!), Spotify, SoundCloud profiles."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_intel: no handle")

    findings: list[Finding] = []

    # 1. Last.fm — real name + country (huge OSINT!)
    try:
        lfm_resp = await client.get(
            "https://www.last.fm/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lfm_resp.status_code == 200:
            html = lfm_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{3,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Last.fm title: "handle – Last.fm" or "Full Name – Last.fm"
            lfm_name = ""
            title_m = re.match(r'^(.+?)\s*[–-]\s*Last\.fm\s*$', og_title, re.I)
            if title_m:
                raw_name = title_m.group(1).strip()
                if raw_name.lower() != handle.lower():
                    lfm_name = raw_name

            if handle.lower() in html.lower() and "scrobbles" in html.lower():
                # Extract real name from page
                real_name_m = re.search(
                    r'<dd[^>]*class="[^"]*real-name[^"]*"[^>]*>\s*([A-Za-z][A-Za-z ]{1,40})\s*</dd>',
                    html
                )
                if not real_name_m:
                    # Try JSON-LD or other patterns
                    real_name_m = re.search(r'"realname"\s*:\s*"([^"]{2,50})"', html)

                if real_name_m:
                    lfm_real_name = real_name_m.group(1).strip()
                    if lfm_real_name and lfm_real_name.lower() != handle.lower():
                        lfm_name = lfm_real_name

                # Extract country
                country_m = re.search(
                    r'<dd[^>]*class="[^"]*country[^"]*"[^>]*>\s*([A-Za-z][A-Za-z ,]{1,40})\s*</dd>',
                    html
                )
                country = ""
                if not country_m:
                    # Try alternate pattern
                    country_m2 = re.search(r'location["\s]+(?:content|value)=["\']+([A-Za-z][A-Za-z ,]{1,40})["\']', html, re.I)
                    if country_m2:
                        country = country_m2.group(1).strip()
                else:
                    country = country_m.group(1).strip()

                # Scrobble count
                scrobble_m = re.search(r'([\d,]+)\s+scrobbles?', html, re.I)
                scrobble_count = scrobble_m.group(1) if scrobble_m else ""

                findings.append(Finding(
                    kind="account", source="music_intel",
                    title="Last.fm: @" + handle
                          + (" (" + lfm_name + ")" if lfm_name else "")
                          + (" | " + scrobble_count + " scrobbles" if scrobble_count else ""),
                    url="https://www.last.fm/user/" + handle,
                    snippet="Last.fm: name=" + (lfm_name or handle)
                            + (" country=" + country if country else "")
                            + (" scrobbles=" + scrobble_count if scrobble_count else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "lastfm"},
                ))

                if lfm_name and lfm_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="music_intel",
                        title="Last.fm real name: " + lfm_name,
                        url="https://www.last.fm/user/" + handle,
                        snippet="Last.fm: real_name=" + lfm_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": lfm_name},
                    ))

                if country:
                    findings.append(Finding(
                        kind="identity", source="music_intel",
                        title="Last.fm country: " + country,
                        url="https://www.last.fm/user/" + handle,
                        snippet="Last.fm: country=" + country,
                        evidence="profile_page", tier=1,
                        data={"class": "location", "value": country},
                    ))
    except Exception:
        pass

    # 2. SoundCloud profile
    try:
        sc_resp = await client.get(
            "https://soundcloud.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sc_resp.status_code == 200:
            html = sc_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_title = og_title_m.group(1).strip() if og_title_m else ""

            sc_name = ""
            # SoundCloud title: "Full Name | Free Listening on SoundCloud"
            sc_m = re.match(r'^(.+?)\s*[\|]\s*(?:Free Listening|Stream tracks)', og_title, re.I)
            if sc_m:
                sc_name = sc_m.group(1).strip()

            if og_title and handle.lower() in html.lower():
                findings.append(Finding(
                    kind="account", source="music_intel",
                    title="SoundCloud: " + (sc_name or ("@" + handle)),
                    url="https://soundcloud.com/" + handle,
                    snippet="SoundCloud: og_title=" + og_title,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "soundcloud"},
                ))

                if sc_name and sc_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="music_intel",
                        title="SoundCloud name: " + sc_name,
                        url="https://soundcloud.com/" + handle,
                        snippet="SoundCloud: og_title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": sc_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="music_intel: no music platform data for: @" + handle)
    return ModuleResult(findings=findings)
