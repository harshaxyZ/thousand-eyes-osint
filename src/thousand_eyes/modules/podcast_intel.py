"""Podcast and audio content platform intelligence.

Podcasters leave real identity traces across show directories.

Sources:
  1. Spotify for Podcasters (keyless!):
     GET https://open.spotify.com/show/{show_id}
     Requires show ID, not handle

  2. Anchor.fm / Spotify Podcasts (keyless!):
     GET https://anchor.fm/{handle}
     og:title: "{Full Name}'s Podcast - Anchor" ← REAL NAME!
     (Anchor is now Spotify for Podcasters)

  3. Apple Podcasts (keyless!):
     GET https://podcasts.apple.com/us/podcast/{handle}/id{id}
     Requires numeric ID
     iTunes Search API (keyless!):
     GET https://itunes.apple.com/search?term={handle}&entity=podcast&limit=5
     Returns: { results: [{ trackName, artistName, feedUrl }] }
     Real author name!

  4. Podchaser (keyless!):
     GET https://www.podchaser.com/creators/{handle}
     og:title: "{Full Name} - Podchaser Creator" ← REAL NAME!
     Shows: podcast appearances, host/guest roles

  5. Buzzsprout (keyless!):
     GET https://www.buzzsprout.com/{id}
     Requires numeric ID

  6. Libsyn (keyless!):
     GET https://{handle}.libsyn.com
     Shows podcast host info

  7. Podomatic (keyless!):
     GET https://{handle}.podomatic.com/
     og:title: "{Full Name}'s Podcast - Podomatic" ← REAL NAME!

  8. SoundCloud (audio — keyless! — already in social_sharing_intel or similar) — SKIP

  9. Mixcloud (DJ mixes — keyless!):
     GET https://www.mixcloud.com/{handle}/
     og:title: "{Full Name} - Mixcloud" ← REAL NAME!
     Shows: mix count, followers, genres

  10. Audiomack (keyless!):
       GET https://audiomack.com/{handle}
       og:title: "{Full Name} | Audiomack" ← REAL NAME!
       Shows: plays, followers

  11. Podbean (keyless!):
       GET https://{handle}.podbean.com
       og:title: "{handle}'s podcast" (not real name usually)

  12. Transistor.fm (keyless!):
       GET https://share.transistor.fm/{id}
       Requires episode ID

  13. Captivate.fm (keyless!):
       Same

  14. Riverside.fm (requires auth) — SKIP

  15. Spotify podcast search (keyless!):
       GET https://itunes.apple.com/search?term={query}&entity=podcast&limit=5
       Name + show info!

STRATEGY: iTunes Search API (keyless! name + show info!), Mixcloud (real name!),
          Audiomack (real name!), Podomatic (real name!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def podcast_intel(client: Client, seed: str) -> ModuleResult:
    """Podcast intel: iTunes search (real name!), Mixcloud (real name!), Audiomack (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="podcast_intel: no handle")

    findings: list[Finding] = []

    # 1. iTunes/Apple Podcasts search (keyless! — real author name!)
    try:
        it_data: Any = await client.get_json(
            "https://itunes.apple.com/search",
            params={"term": handle, "entity": "podcast", "limit": "5"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(it_data, dict) and it_data.get("results"):
            for result in it_data.get("results") or []:
                artist = result.get("artistName") or ""
                track = result.get("trackName") or ""
                # Only match if the handle appears in the artist name or track name
                if (artist and handle.lower() in artist.lower()) or (track and handle.lower() in track.lower()):
                    if artist and artist.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="podcast_intel",
                            title="Apple Podcasts: " + track + " → " + artist,
                            url=result.get("trackViewUrl") or "https://podcasts.apple.com",
                            snippet="Apple Podcasts: podcast=" + track
                                    + " author=" + artist,
                            evidence="api_check", tier=1,
                            data={"class": "identity", "platform": "apple_podcasts",
                                  "value": handle,
                                  "real_name": artist,
                                  "show": track},
                        ))
                        break
    except Exception:
        pass

    # 2. Mixcloud (real name!)
    try:
        mc_resp = await client.get(
            "https://www.mixcloud.com/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mc_resp.status_code == 200:
            html2 = mc_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            mc_name = re.sub(r'\s*[-–]\s*Mixcloud.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if mc_name and mc_name.lower() != handle.lower() and "mixcloud" not in mc_name.lower():
                findings.append(Finding(
                    kind="identity", source="podcast_intel",
                    title="Mixcloud: @" + handle + " → " + mc_name,
                    url="https://www.mixcloud.com/" + handle + "/",
                    snippet="Mixcloud: handle=" + handle + " name=" + mc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "mixcloud",
                          "value": handle,
                          "real_name": mc_name},
                ))
    except Exception:
        pass

    # 3. Audiomack (real name!)
    try:
        am_resp = await client.get(
            "https://audiomack.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if am_resp.status_code == 200:
            html3 = am_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            am_name = re.sub(r'\s*\|\s*Audiomack.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if am_name and am_name.lower() != handle.lower() and "audiomack" not in am_name.lower():
                findings.append(Finding(
                    kind="identity", source="podcast_intel",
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
        return ModuleResult(error="podcast_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
