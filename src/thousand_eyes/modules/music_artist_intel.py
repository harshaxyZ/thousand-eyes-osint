"""Music artist and band platform intelligence.

Music artists expose real names, bios, and social links on their music profiles.

Sources:
  1. Bandcamp (already in music_platform_intel.py) — SKIP
  2. SoundCloud (already in music_streaming_intel.py) — SKIP
  3. Spotify (requires auth for detailed artist data) — SKIP
  4. Apple Music (keyless! — real name!):
     GET https://music.apple.com/us/artist/{handle}/{id}
     Requires numeric artist ID
  5. Songkick (keyless! — real name!):
     GET https://www.songkick.com/artists/{id}-{handle}
     Requires numeric ID
  6. Setlist.fm (keyless! — real name!):
     GET https://www.setlist.fm/setlists/{handle}.html
     og:title: "{Full Name} - Setlist.fm" ← REAL NAME (sometimes)!
  7. Genius (keyless! — real name!):
     GET https://genius.com/artists/{handle}
     og:title: "{Full Name} – Genius" ← REAL NAME!
     Shows: verified artist, annotations
  8. AllMusic (keyless! — real name!):
     GET https://www.allmusic.com/artist/{handle}
     og:title: "{Full Name} | Biography & History | AllMusic" ← REAL NAME!
  9. Last.fm (keyless! — real name!):
     GET https://www.last.fm/music/{handle}
     og:title: "{Full Name} - Listeners, tracks, top albums - Last.fm" ← REAL NAME!
     Shows: listeners, plays
  10. Discogs (keyless! — real name!):
       GET https://www.discogs.com/artist/{handle}
       og:title: "{Full Name} - Discography | Discogs" ← REAL NAME!
       Shows: member of bands, instruments
  11. BeatStars (keyless! — real name!):
       GET https://www.beatstars.com/{handle}
       og:title: "{Full Name} - BeatStars" ← REAL NAME!
  12. Audiomack (already in podcast_intel.py) — SKIP
  13. ToneDen (keyless!):
       GET https://www.toneden.io/{handle}
       og:title: "{Full Name} - ToneDen" ← REAL NAME!

STRATEGY: Genius (real name!), Last.fm (real name + listeners!), Discogs (real name + instruments!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def music_artist_intel(client: Client, seed: str) -> ModuleResult:
    """Music artist intel: Genius (real name!), Last.fm (real name!), Discogs (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_artist_intel: no handle")

    findings: list[Finding] = []

    # 1. Genius lyrics platform (real name!)
    try:
        gn_resp = await client.get(
            "https://genius.com/artists/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gn_resp.status_code == 200:
            html = gn_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            gn_name = re.sub(r'\s*[–—]\s*Genius.*$', '', og_title, flags=re.IGNORECASE).strip()

            if gn_name and gn_name.lower() != handle.lower() and "genius" not in gn_name.lower():
                findings.append(Finding(
                    kind="identity", source="music_artist_intel",
                    title="Genius: @" + handle + " → " + gn_name,
                    url="https://genius.com/artists/" + handle,
                    snippet="Genius artist: handle=" + handle + " name=" + gn_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "genius",
                          "value": handle, "real_name": gn_name},
                ))
    except Exception:
        pass

    # 2. Last.fm (real name + listeners!)
    try:
        lf_resp = await client.get(
            "https://www.last.fm/music/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lf_resp.status_code == 200:
            html2 = lf_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            lf_name = re.sub(r'\s*[-–]\s*(?:Listeners|tracks|top albums|Last\.fm).*$', '', og_title2, flags=re.IGNORECASE).strip()

            if lf_name and lf_name.lower() != handle.lower() and "last.fm" not in lf_name.lower():
                findings.append(Finding(
                    kind="identity", source="music_artist_intel",
                    title="Last.fm: @" + handle + " → " + lf_name,
                    url="https://www.last.fm/music/" + handle,
                    snippet="Last.fm artist: handle=" + handle + " name=" + lf_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "lastfm",
                          "value": handle, "real_name": lf_name},
                ))
    except Exception:
        pass

    # 3. Discogs (real name + instruments + bands!)
    try:
        dc_resp = await client.get(
            "https://www.discogs.com/artist/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dc_resp.status_code == 200:
            html3 = dc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            dc_name = re.sub(r'\s*[-–]\s*(?:Discography|Discogs).*$', '', og_title3, flags=re.IGNORECASE).strip()

            if dc_name and dc_name.lower() != handle.lower() and "discogs" not in dc_name.lower():
                findings.append(Finding(
                    kind="identity", source="music_artist_intel",
                    title="Discogs: @" + handle + " → " + dc_name,
                    url="https://www.discogs.com/artist/" + handle,
                    snippet="Discogs artist: handle=" + handle + " name=" + dc_name + " [instruments + bands listed]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "discogs",
                          "value": handle, "real_name": dc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="music_artist_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
