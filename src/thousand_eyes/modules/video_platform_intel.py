"""Video platform intelligence — Vimeo, Dailymotion, Rumble deep intel.

Professional video creators often use real names on video platforms.

Sources:
  1. Vimeo (keyless!):
     GET https://vimeo.com/{handle}
     og:title: "{Full Name} on Vimeo" ← REAL NAME!
     og:description: bio

     Vimeo API (keyless! for public data):
     GET https://vimeo.com/api/v2/user/{handle}/info.json
     Returns: {
       "id": N,
       "display_name": "Full Name",
       "url": "https://vimeo.com/{handle}",
       "location": "City, Country",
       "bio": "...",
       "created_on": "YYYY-MM-DD",
       "total_videos_uploaded": N,
       "total_contacts": N,
       "total_followers": N,
       "total_following": N
     }
     Incredible keyless endpoint! Real name + location + follower count!

  2. Dailymotion (keyless!):
     GET https://api.dailymotion.com/user/{handle}?fields=id,username,fullname,description,avatar_120_url,country,language,url
     Returns JSON with fullname + country!

  3. Rumble (keyless!):
     GET https://rumble.com/c/{handle}
     og:title has channel name
     Subscription count sometimes in page

  4. BitChute (keyless!):
     GET https://www.bitchute.com/channel/{handle}/
     og:title: channel name

  5. Odysee / LBRY (keyless!):
     GET https://odysee.com/@{handle}/
     og:title: "{Full Name} - Odysee" ← REAL NAME!

STRATEGY: Vimeo v2 API is keyless and gives real name + location + follower count!
Dailymotion API also gives fullname + country!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def video_platform_intel(client: Client, seed: str) -> ModuleResult:
    """Video platform intel: Vimeo API (name + location!), Dailymotion API (fullname + country!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="video_platform_intel: no handle")

    findings: list[Finding] = []

    # 1. Vimeo API v2 (keyless! — REAL NAME + location + follower count!)
    try:
        vimeo_data = await client.get_json(
            "https://vimeo.com/api/v2/user/" + handle + "/info.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(vimeo_data, dict) and vimeo_data.get("display_name"):
            v_name = vimeo_data.get("display_name") or ""
            v_location = vimeo_data.get("location") or ""
            v_bio = vimeo_data.get("bio") or ""
            v_followers = vimeo_data.get("total_followers") or 0
            v_videos = vimeo_data.get("total_videos_uploaded") or 0

            if v_name and v_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="video_platform_intel",
                    title="Vimeo: @" + handle + " → " + v_name
                          + (" (" + v_location + ")" if v_location else "")
                          + (" " + str(v_followers) + " followers" if v_followers else ""),
                    url="https://vimeo.com/" + handle,
                    snippet="Vimeo: handle=" + handle
                            + " name=" + v_name
                            + (" location=" + v_location if v_location else "")
                            + (" followers=" + str(v_followers) if v_followers else "")
                            + (" videos=" + str(v_videos) if v_videos else "")
                            + (" bio=" + v_bio[:30] if v_bio else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "vimeo",
                          "value": handle,
                          "real_name": v_name,
                          "location": v_location},
                ))
    except Exception:
        pass

    # 2. Dailymotion API (keyless! — fullname + country!)
    try:
        dm_data = await client.get_json(
            "https://api.dailymotion.com/user/" + handle,
            params={"fields": "id,username,fullname,description,country,language,url"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(dm_data, dict) and dm_data.get("fullname"):
            dm_name = dm_data.get("fullname") or ""
            dm_country = dm_data.get("country") or ""
            dm_desc = dm_data.get("description") or ""

            if dm_name and dm_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="video_platform_intel",
                    title="Dailymotion: @" + handle + " → " + dm_name
                          + (" (" + dm_country + ")" if dm_country else ""),
                    url="https://www.dailymotion.com/" + handle,
                    snippet="Dailymotion: handle=" + handle
                            + " name=" + dm_name
                            + (" country=" + dm_country if dm_country else "")
                            + (" desc=" + dm_desc[:30] if dm_desc else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "dailymotion",
                          "value": handle,
                          "real_name": dm_name,
                          "country": dm_country},
                ))
    except Exception:
        pass

    # 3. Odysee (keyless!)
    try:
        od_resp = await client.get(
            "https://odysee.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if od_resp.status_code == 200:
            html = od_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            od_name = re.sub(r'\s*[-–]\s*Odysee$', '', og_title).strip()

            if od_name and od_name.lower() != handle.lower() and "odysee" not in od_name.lower():
                findings.append(Finding(
                    kind="identity", source="video_platform_intel",
                    title="Odysee: @" + handle + " → " + od_name,
                    url="https://odysee.com/@" + handle,
                    snippet="Odysee: handle=" + handle + " name=" + od_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "odysee",
                          "value": handle,
                          "real_name": od_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="video_platform_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
