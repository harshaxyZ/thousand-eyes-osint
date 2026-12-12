"""Podcast and audio platform intelligence.

Podcasters expose real identities and show details through podcast directories.

Sources:
  1. Spotify Podcasts (keyless! — real name!):
     GET https://open.spotify.com/show/{id}
     Requires Spotify show ID, not username
  2. Apple Podcasts (keyless! — real name!):
     GET https://podcasts.apple.com/us/podcast/{handle}/id{id}
     Requires iTunes ID
  3. Podchaser (keyless! — real name!):
     GET https://www.podchaser.com/creators/{handle}
     og:title: "{Full Name} - Podchaser" ← REAL NAME!
     Shows: shows hosted, episodes, reviews
  4. Listen Notes (keyless!):
     Not profile-based by username
  5. Pocket Casts (keyless!):
     Not publicly browsable by username
  6. Overcast (keyless!):
     Not profile-based by username
  7. Buzzsprout (keyless! — real name!):
     GET https://www.buzzsprout.com/{handle}
     og:title: "{Podcast Name} - Buzzsprout" (may include host name)
  8. Anchor / Spotify for Podcasters (keyless! — real name!):
     GET https://anchor.fm/{handle}
     og:title: "{Full Name}'s Podcast - Anchor" ← REAL NAME!
  9. Podbean (keyless! — real name!):
     GET https://www.podbean.com/podcast-detail/channel/{handle}
     og:title: "{Full Name} - Podbean" ← REAL NAME!
     Shows: episodes, subscribers
  10. Libsyn (keyless! — real name!):
       GET https://{handle}.libsyn.com
       og:title: "{Full Name}'s Podcast - Libsyn" ← REAL NAME!
  11. Spreaker (keyless! — real name!):
       GET https://www.spreaker.com/user/{handle}
       og:title: "{Full Name} - Spreaker" ← REAL NAME!
       Shows: shows, episodes, followers
  12. SoundCloud (already in social_profiles.py) — SKIP
  13. Audioboom (keyless! — real name!):
       GET https://audioboom.com/{handle}
       og:title: "{Full Name} - Audioboom" ← REAL NAME!

STRATEGY: Podchaser (real name!), Spreaker (real name!), Audioboom (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def podcast_audio_intel(client: Client, seed: str) -> ModuleResult:
    """Podcast intel: Podchaser (real name!), Spreaker (real name!), Audioboom."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="podcast_audio_intel: no handle")

    findings: list[Finding] = []

    # 1. Podchaser (real name + shows!)
    try:
        pc_resp = await client.get(
            "https://www.podchaser.com/creators/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pc_resp.status_code == 200:
            html = pc_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            pc_name = re.sub(r'\s*[-–]\s*Podchaser.*$', '', og_title, flags=re.IGNORECASE).strip()

            if pc_name and pc_name.lower() != handle.lower() and "podchaser" not in pc_name.lower():
                findings.append(Finding(
                    kind="identity", source="podcast_audio_intel",
                    title="Podchaser: @" + handle + " → " + pc_name,
                    url="https://www.podchaser.com/creators/" + handle,
                    snippet="Podchaser: handle=" + handle + " name=" + pc_name + " [podcast host + episodes]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "podchaser",
                          "value": handle, "real_name": pc_name},
                ))
    except Exception:
        pass

    # 2. Spreaker (real name + episodes!)
    try:
        sp_resp = await client.get(
            "https://www.spreaker.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sp_resp.status_code == 200:
            html2 = sp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            sp_name = re.sub(r'\s*[-–]\s*Spreaker.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sp_name and sp_name.lower() != handle.lower() and "spreaker" not in sp_name.lower():
                findings.append(Finding(
                    kind="identity", source="podcast_audio_intel",
                    title="Spreaker: @" + handle + " → " + sp_name,
                    url="https://www.spreaker.com/user/" + handle,
                    snippet="Spreaker: handle=" + handle + " name=" + sp_name + " [podcast + episodes + followers]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "spreaker",
                          "value": handle, "real_name": sp_name},
                ))
    except Exception:
        pass

    # 3. Audioboom (real name!)
    try:
        ab_resp = await client.get(
            "https://audioboom.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ab_resp.status_code == 200:
            html3 = ab_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ab_name = re.sub(r'\s*[-–]\s*Audioboom.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ab_name and ab_name.lower() != handle.lower() and "audioboom" not in ab_name.lower():
                findings.append(Finding(
                    kind="identity", source="podcast_audio_intel",
                    title="Audioboom: @" + handle + " → " + ab_name,
                    url="https://audioboom.com/" + handle,
                    snippet="Audioboom: handle=" + handle + " name=" + ab_name + " [audio + podcast]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "audioboom",
                          "value": handle, "real_name": ab_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="podcast_audio_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
