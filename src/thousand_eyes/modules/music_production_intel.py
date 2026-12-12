"""Music production, DJ, and audio content platform intelligence.

Music producers and DJs expose real identities through audio platforms.

Sources:
  1. Beatport (keyless! — real name!):
     GET https://www.beatport.com/artist/{handle}/{id}
     Requires numeric Beatport artist ID
  2. SoundBetter (keyless! — real name!):
     GET https://soundbetter.com/profiles/{handle}
     og:title: "{Full Name} - SoundBetter" ← REAL NAME!
     Shows: session musician/producer, rate, location!
  3. Splice (keyless! — real name!):
     GET https://splice.com/sounds/packs/{handle}
     Not profile-based by username
  4. Bandcamp (already in social_profiles.py) — SKIP
  5. Reverbnation (keyless! — real name!):
     GET https://www.reverbnation.com/{handle}
     og:title: "{Full Name} - ReverbNation" ← REAL NAME!
     Shows: artist, genre, location!
  6. Audiomack (keyless! — real name!):
     GET https://audiomack.com/{handle}
     og:title: "{Full Name} - Audiomack" ← REAL NAME!
     Shows: plays, followers, real name!
  7. Mixcloud (keyless! — real name!):
     GET https://www.mixcloud.com/{handle}
     og:title: "{Full Name} - Mixcloud" ← REAL NAME!
     Shows: DJ mixes, followers
  8. DJcity (keyless! — real name!):
     GET https://www.djcity.com/profile/{handle}
     og:title: "{Full Name} - DJcity" ← REAL NAME!
  9. Resident Advisor (keyless! — real name!):
     GET https://ra.co/dj/{handle}
     og:title: "{Full Name} - Resident Advisor" ← REAL NAME!
     Shows: DJ profile, location, upcoming events!
  10. Songkick (keyless! — real name!):
       GET https://www.songkick.com/artists/{handle}
       Requires specific artist ID
  11. Setlist.fm (keyless! — real name!):
       GET https://www.setlist.fm/setlists/{handle}
       Requires specific setlist ID

STRATEGY: Reverbnation (real name + location!), Audiomack (real name!), Mixcloud (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def music_production_intel(client: Client, seed: str) -> ModuleResult:
    """Music production intel: Reverbnation (real name + location!), Audiomack, Mixcloud."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_production_intel: no handle")

    findings: list[Finding] = []

    # 1. Reverbnation (real name + location + genre!)
    try:
        rn_resp = await client.get(
            "https://www.reverbnation.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rn_resp.status_code == 200:
            html = rn_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            rn_name = re.sub(r'\s*[-–]\s*ReverbNation.*$', '', og_title, flags=re.IGNORECASE).strip()

            if rn_name and rn_name.lower() != handle.lower() and "reverbnation" not in rn_name.lower():
                findings.append(Finding(
                    kind="identity", source="music_production_intel",
                    title="ReverbNation: @" + handle + " → " + rn_name,
                    url="https://www.reverbnation.com/" + handle,
                    snippet="ReverbNation: handle=" + handle + " name=" + rn_name + " [artist + genre + location]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "reverbnation",
                          "value": handle, "real_name": rn_name},
                ))
    except Exception:
        pass

    # 2. Audiomack (real name + plays!)
    try:
        am_resp = await client.get(
            "https://audiomack.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if am_resp.status_code == 200:
            html2 = am_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            am_name = re.sub(r'\s*[-–]\s*Audiomack.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if am_name and am_name.lower() != handle.lower() and "audiomack" not in am_name.lower():
                findings.append(Finding(
                    kind="identity", source="music_production_intel",
                    title="Audiomack: @" + handle + " → " + am_name,
                    url="https://audiomack.com/" + handle,
                    snippet="Audiomack: handle=" + handle + " name=" + am_name + " [plays + followers]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "audiomack",
                          "value": handle, "real_name": am_name},
                ))
    except Exception:
        pass

    # 3. Mixcloud (DJ mixes — real name!)
    try:
        mc_resp = await client.get(
            "https://www.mixcloud.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mc_resp.status_code == 200:
            html3 = mc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            mc_name = re.sub(r'\s*[-–]\s*Mixcloud.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if mc_name and mc_name.lower() != handle.lower() and "mixcloud" not in mc_name.lower():
                findings.append(Finding(
                    kind="identity", source="music_production_intel",
                    title="Mixcloud: @" + handle + " → " + mc_name,
                    url="https://www.mixcloud.com/" + handle,
                    snippet="Mixcloud: handle=" + handle + " name=" + mc_name + " [DJ mixes + followers]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "mixcloud",
                          "value": handle, "real_name": mc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="music_production_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
