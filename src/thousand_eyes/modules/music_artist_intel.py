"""Music artist and label intelligence.

Artists register on music distribution platforms — these are authoritative sources.

Sources:
  1. Spotify (keyless!):
     GET https://open.spotify.com/artist/{id}
     Requires artist ID, not handle

     Spotify search (requires client_credentials — keyless with PKCE):
     Needs OAuth token exchange — SKIP keyless

  2. AllMusic (keyless!):
     GET https://www.allmusic.com/artist/{handle}
     og:title: "{Full Name} | AllMusic" ← REAL NAME + biography!

  3. Discogs (keyless!):
     GET https://www.discogs.com/artist/{id}
     Requires artist ID

     Discogs artist search (keyless!):
     GET https://api.discogs.com/database/search?q={handle}&type=artist
     Returns: { results: [{title, id, uri}] }
     title is artist name!

  4. Bandcamp (keyless! — already in music_streaming_intel.py) — SKIP

  5. ReverbNation (keyless!):
     GET https://www.reverbnation.com/{handle}
     og:title: "{Full Name} - ReverbNation" ← REAL NAME!
     Shows: location, genre, fans!

  6. SoundCloud (keyless! — already in music_streaming_intel.py) — SKIP

  7. MusicBrainz (open music database — keyless!):
     GET https://musicbrainz.org/ws/2/artist/?query=artist:{handle}&fmt=json
     Returns: { artists: [{name, country, life-span, begin-area}] }
     Real name + country + birth area!

  8. Last.fm (keyless! — API):
     GET https://ws.audioscrobbler.com/2.0/?method=artist.getinfo&artist={handle}&api_key=...
     Requires API key — SKIP

     Last.fm profile page (keyless!):
     GET https://www.last.fm/user/{handle}
     og:title: "{handle} – Last.fm" (not real name usually)

  9. Genius (lyrics — keyless!):
     GET https://genius.com/artists/{handle}
     og:title: "{Full Name} - Genius" ← REAL NAME!
     Shows: verified artist badge, songs, bio

  10. Rate Your Music (keyless!):
       GET https://rateyourmusic.com/artist/{handle}/
       og:title: "{Full Name} - Rate Your Music" ← REAL NAME!

  11. Songkick (live events — keyless!):
       GET https://www.songkick.com/artists/{id}
       Requires numeric ID

  12. Bandsintown (keyless!):
       GET https://www.bandsintown.com/a/{handle}
       og:title: "{Full Name} | Bandsintown" ← REAL NAME!
       Also: upcoming shows + venues = location intel!

  13. Metal Archives (keyless!):
       GET https://www.metal-archives.com/artists/{handle}/{id}
       Metal musicians database

STRATEGY: MusicBrainz API (real name + country + birth area!), Discogs API, Genius (real name!),
          ReverbNation (real name + location!), Bandsintown (name + upcoming shows!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def music_artist_intel(client: Client, seed: str) -> ModuleResult:
    """Music artist intel: MusicBrainz API (name + country!), Genius (real name!), ReverbNation."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_artist_intel: no handle")

    findings: list[Finding] = []

    # 1. MusicBrainz artist search API (keyless! — real name + country + birth area!)
    try:
        mb_data: Any = await client.get_json(
            "https://musicbrainz.org/ws/2/artist/",
            params={"query": "artist:" + handle, "fmt": "json", "limit": "3"},
            headers={"User-Agent": "thousand-eyes OSINT/1.0"},
        )
        if isinstance(mb_data, dict) and mb_data.get("artists"):
            artists = mb_data.get("artists") or []
            for artist in artists[:2]:
                mb_name = artist.get("name") or ""
                mb_country = artist.get("country") or ""
                mb_type = artist.get("type") or ""
                mb_gender = artist.get("gender") or ""
                life_span = artist.get("life-span") or {}
                mb_begin = life_span.get("begin") or ""
                mb_area = (artist.get("begin-area") or {}).get("name") or ""
                score = artist.get("score") or 0

                if mb_name and int(score) > 60:
                    findings.append(Finding(
                        kind="identity", source="music_artist_intel",
                        title="MusicBrainz: " + mb_name
                              + (" [" + mb_type + "]" if mb_type else "")
                              + (" (" + mb_country + ")" if mb_country else ""),
                        url="https://musicbrainz.org/artist/" + (artist.get("id") or ""),
                        snippet="MusicBrainz: name=" + mb_name
                                + (" country=" + mb_country if mb_country else "")
                                + (" type=" + mb_type if mb_type else "")
                                + (" begin=" + mb_begin if mb_begin else "")
                                + (" area=" + mb_area if mb_area else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "musicbrainz",
                              "value": handle,
                              "real_name": mb_name,
                              "country": mb_country,
                              "type": mb_type},
                    ))
                    break
    except Exception:
        pass

    # 2. Genius artist profile (real name!)
    try:
        gn_resp = await client.get(
            "https://genius.com/artists/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gn_resp.status_code == 200:
            html2 = gn_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            gn_name = re.sub(r'\s*[-–]\s*Genius.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if gn_name and gn_name.lower() != handle.lower() and "genius" not in gn_name.lower():
                findings.append(Finding(
                    kind="identity", source="music_artist_intel",
                    title="Genius: @" + handle + " → " + gn_name,
                    url="https://genius.com/artists/" + handle,
                    snippet="Genius: handle=" + handle + " name=" + gn_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "genius",
                          "value": handle,
                          "real_name": gn_name},
                ))
    except Exception:
        pass

    # 3. ReverbNation (real name + location + fans!)
    try:
        rn_resp = await client.get(
            "https://www.reverbnation.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rn_resp.status_code == 200:
            html3 = rn_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            og_desc3 = og_desc_m3.group(1).strip() if og_desc_m3 else ""
            rn_name = re.sub(r'\s*[-–]\s*ReverbNation.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if rn_name and rn_name.lower() != handle.lower() and "reverb" not in rn_name.lower():
                findings.append(Finding(
                    kind="identity", source="music_artist_intel",
                    title="ReverbNation: @" + handle + " → " + rn_name,
                    url="https://www.reverbnation.com/" + handle,
                    snippet="ReverbNation: handle=" + handle
                            + " name=" + rn_name
                            + (" desc=" + og_desc3[:40] if og_desc3 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "reverbnation",
                          "value": handle,
                          "real_name": rn_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="music_artist_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
