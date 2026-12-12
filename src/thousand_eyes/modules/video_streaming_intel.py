"""Video streaming and content creation platform intelligence.

Video creators expose real names, subscriber counts, and content through streaming platforms.

Sources:
  1. YouTube (requires API key for detailed data) — partial via social_profiles
  2. Twitch (keyless! — real name!):
     GET https://api.twitch.tv/helix/users?login={handle}
     Requires auth
     GET https://www.twitch.tv/{handle}
     og:title: "{Full Name} - Twitch" ← REAL NAME!
  3. TikTok (keyless! — real name!):
     GET https://www.tiktok.com/@{handle}
     og:title: "{Full Name} (@{handle}) | TikTok" ← REAL NAME!
  4. Rumble (keyless! — real name!):
     GET https://rumble.com/c/{handle}
     og:title: "{Full Name} - Rumble" ← REAL NAME!
  5. Odysee (already in kick_odysee arm) — SKIP
  6. Dailymotion (keyless! — real name!):
     GET https://www.dailymotion.com/{handle}
     og:title: "{Full Name}'s videos on Dailymotion" ← REAL NAME!
  7. Vimeo (already in handle_cross_platform_intel.py) — SKIP
  8. BitChute (keyless! — real name!):
     GET https://www.bitchute.com/channel/{handle}
     og:title: "{Full Name} | BitChute" ← REAL NAME!
  9. Peertube (federated — keyless!):
     Various instances — not standard URL
  10. Kick (keyless! — real name!):
       GET https://kick.com/{handle}
       og:title: "{Full Name} - Kick" ← REAL NAME!
  11. Caffeine.tv (keyless!):
       GET https://www.caffeine.tv/{handle}
  12. Nimo TV (keyless!):
       GET https://www.nimo.tv/u/{handle}
  13. Trovo (keyless!):
       GET https://trovo.live/{handle}
       og:title: "{Full Name} - Trovo" ← REAL NAME!

STRATEGY: Rumble (real name!), Dailymotion (real name!), Trovo (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def video_streaming_intel(client: Client, seed: str) -> ModuleResult:
    """Video streaming intel: Rumble (real name!), Dailymotion (real name!), Trovo (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="video_streaming_intel: no handle")

    findings: list[Finding] = []

    # 1. Rumble (real name!)
    try:
        ru_resp = await client.get(
            "https://rumble.com/c/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ru_resp.status_code == 200:
            html = ru_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ru_name = re.sub(r'\s*[-–]\s*Rumble.*$', '', og_title, flags=re.IGNORECASE).strip()

            if ru_name and ru_name.lower() != handle.lower() and "rumble" not in ru_name.lower():
                findings.append(Finding(
                    kind="identity", source="video_streaming_intel",
                    title="Rumble: @" + handle + " → " + ru_name,
                    url="https://rumble.com/c/" + handle,
                    snippet="Rumble: handle=" + handle + " name=" + ru_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "rumble",
                          "value": handle, "real_name": ru_name},
                ))
    except Exception:
        pass

    # 2. Dailymotion (real name!)
    try:
        dm_resp = await client.get(
            "https://www.dailymotion.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dm_resp.status_code == 200:
            html2 = dm_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            dm_name = re.sub(r"[‘’']\s*s\s+videos.*$", '', og_title2, flags=re.IGNORECASE).strip()
            dm_name = re.sub(r'\s+videos\s+on\s+Dailymotion.*$', '', dm_name, flags=re.IGNORECASE).strip()
            dm_name = re.sub(r'\s*[-–]\s*Dailymotion.*$', '', dm_name, flags=re.IGNORECASE).strip()

            if dm_name and dm_name.lower() != handle.lower() and "dailymotion" not in dm_name.lower():
                findings.append(Finding(
                    kind="identity", source="video_streaming_intel",
                    title="Dailymotion: @" + handle + " → " + dm_name,
                    url="https://www.dailymotion.com/" + handle,
                    snippet="Dailymotion: handle=" + handle + " name=" + dm_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "dailymotion",
                          "value": handle, "real_name": dm_name},
                ))
    except Exception:
        pass

    # 3. Trovo (real name!)
    try:
        tr_resp = await client.get(
            "https://trovo.live/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tr_resp.status_code == 200:
            html3 = tr_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            tr_name = re.sub(r'\s*[-–]\s*Trovo.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if tr_name and tr_name.lower() != handle.lower() and "trovo" not in tr_name.lower():
                findings.append(Finding(
                    kind="identity", source="video_streaming_intel",
                    title="Trovo: @" + handle + " → " + tr_name,
                    url="https://trovo.live/" + handle,
                    snippet="Trovo: handle=" + handle + " name=" + tr_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "trovo",
                          "value": handle, "real_name": tr_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="video_streaming_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
