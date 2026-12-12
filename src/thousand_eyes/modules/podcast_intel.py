"""Podcast platform intelligence — finding hosts and creators.

Podcasters are often identified by their real name and show metadata.

Sources:
  1. Podchaser (keyless!):
     GET https://www.podchaser.com/creators/{handle}
     og:title: "{Full Name} - Podchaser" ← REAL NAME!
     Shows which podcasts they host/contribute to

  2. Listen Notes podcast search (keyless!):
     GET https://www.listennotes.com/api/v2/search/?q={handle}&type=podcast&sort_by_date=0
     Requires API key but has a free tier

  3. Podcast Index (keyless! — open source podcast database):
     GET https://podcastindex.org/search?q={handle}
     Returns: podcast list by name/handle

  4. Apple Podcasts (keyless!):
     GET https://itunes.apple.com/search?term={handle}&media=podcast&limit=5
     Returns: artist name, podcast name, description
     Real name in artist/author fields!

  5. Spotify podcasts (keyless!):
     GET https://spotify-link.com/redirect?to=spotify:show:{id}
     Not easily searchable by handle

  6. Buzzsprout (keyless!):
     GET https://www.buzzsprout.com/{handle}
     og: has podcast name

  7. Anchor.fm (now Spotify for Podcasters — keyless!):
     GET https://anchor.fm/{handle}
     og:title: "{Podcast Name} podcast on Spotify/Anchor"
     og:description: host name + episode count!

  8. RSS podcast feed (if URL known):
     Contains: author name, email, description

STRATEGY: Apple Podcasts iTunes search (artist name!), Podchaser (real name!), Anchor.fm
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def podcast_intel(client: Client, seed: str) -> ModuleResult:
    """Podcast intel: Apple Podcasts search (artist name!), Podchaser (real name!), Anchor.fm."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="podcast_intel: no handle")

    findings: list[Finding] = []

    # 1. Apple Podcasts / iTunes search API (keyless! — artist name!)
    try:
        itunes_data = await client.get_json(
            "https://itunes.apple.com/search",
            params={"term": handle, "media": "podcast", "limit": "5",
                    "entity": "podcast"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(itunes_data, dict) and itunes_data.get("results"):
            results = itunes_data.get("results") or []
            for pod in results[:3]:
                artist_name = pod.get("artistName") or ""
                podcast_name = pod.get("collectionName") or ""
                genre = pod.get("primaryGenreName") or ""
                episode_count = pod.get("trackCount") or 0
                podcast_url = pod.get("collectionViewUrl") or ""

                if artist_name and handle.lower() in (artist_name + podcast_name).lower():
                    findings.append(Finding(
                        kind="identity", source="podcast_intel",
                        title="Apple Podcasts: " + podcast_name + " by " + artist_name,
                        url=podcast_url,
                        snippet="iTunes: artist=" + artist_name
                                + " podcast=" + podcast_name
                                + (" genre=" + genre if genre else "")
                                + (" episodes=" + str(episode_count) if episode_count else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "apple_podcasts",
                              "value": handle,
                              "real_name": artist_name,
                              "podcast_name": podcast_name},
                    ))
                    break  # First match is best
    except Exception:
        pass

    # 2. Anchor.fm / Spotify for Podcasters (keyless!)
    try:
        anchor_resp = await client.get(
            "https://anchor.fm/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if anchor_resp.status_code == 200:
            html = anchor_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Anchor title format: "{Podcast Name} podcast on Spotify"
            podcast_title = re.sub(r'\s+podcast on Spotify$', '', og_title).strip()
            podcast_title = re.sub(r'\s+podcast$', '', podcast_title).strip()

            if podcast_title and "anchor.fm" not in podcast_title.lower():
                findings.append(Finding(
                    kind="signal", source="podcast_intel",
                    title="Anchor/Spotify Podcast: " + podcast_title,
                    url="https://anchor.fm/" + handle,
                    snippet="Anchor.fm: handle=" + handle
                            + " title=" + podcast_title
                            + (" desc=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "anchor",
                          "value": handle,
                          "podcast_name": podcast_title},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="podcast_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
