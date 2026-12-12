"""Livestreaming and content creation platform intelligence.

Livestreamers build strong brand identities often revealing real names.

Sources:
  1. Twitch (keyless! — already in twitch arms) — SKIP

  2. YouTube Live (keyless! — already in youtube arms) — SKIP

  3. Facebook Gaming (requires login) — SKIP

  4. Kick.com (new Twitch competitor — keyless!):
     GET https://kick.com/{handle}
     og:title: "{handle} Live Stream and Videos | Kick" (not real name usually)
     But: verified streamers show real names!

  5. Rumble (keyless!):
     GET https://rumble.com/c/{handle}
     og:title: "{Full Name} - Rumble" ← REAL NAME!
     Shows: subscribers, views

  6. Trovo (Tencent streaming — keyless!):
     GET https://trovo.live/{handle}
     og:title: "{handle} - Trovo" (not real name usually)

  7. Nimo TV (Asia streaming — keyless!):
     GET https://www.nimo.tv/{handle}

  8. Caffeine.tv (keyless!):
     GET https://www.caffeine.tv/{handle}
     og:title: "{Full Name} - Caffeine" ← REAL NAME!

  9. DLive (blockchain streaming — keyless!):
     GET https://dlive.tv/{handle}
     og:title: "{Full Name}" ← REAL NAME!

  10. Theta.tv (blockchain streaming — keyless!):
       GET https://www.theta.tv/{handle}
       og:title: "{handle}"

  11. StreamElements (overlay platform):
       Leaderboards and tip alerts — public
       GET https://api.streamelements.com/kappa/v2/channels/{handle}
       Returns: displayName, alias, country, followers

  12. Streamlabs (keyless!):
       GET https://streamlabs.com/{handle}
       Tip alert pages sometimes visible

  13. Throne (wishlist for streamers — keyless!):
       GET https://throne.com/{handle}
       og:title: "{Full Name}'s Throne" ← REAL NAME!
       Streamer wishlists — reveals first+last name!

  14. ExtraLife (charity gaming — keyless!):
       GET https://www.extra-life.org/participant/{id}
       Requires participant ID

STRATEGY: Rumble (real name + subscribers!), Throne (real name!), StreamElements API (name + country!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def livestream_intel(client: Client, seed: str) -> ModuleResult:
    """Livestream intel: Rumble (real name!), Throne wishlist (real name!), StreamElements API."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="livestream_intel: no handle")

    findings: list[Finding] = []

    # 1. Rumble (real name!)
    try:
        rm_resp = await client.get(
            "https://rumble.com/c/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rm_resp.status_code == 200:
            html = rm_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            rm_name = re.sub(r'\s*[-–]\s*Rumble.*$', '', og_title, flags=re.IGNORECASE).strip()

            if rm_name and rm_name.lower() != handle.lower() and "rumble" not in rm_name.lower():
                findings.append(Finding(
                    kind="identity", source="livestream_intel",
                    title="Rumble: @" + handle + " → " + rm_name,
                    url="https://rumble.com/c/" + handle,
                    snippet="Rumble: handle=" + handle
                            + " name=" + rm_name
                            + (" desc=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "rumble",
                          "value": handle,
                          "real_name": rm_name},
                ))
    except Exception:
        pass

    # 2. Throne (streamer wishlist — real name!)
    try:
        th_resp = await client.get(
            "https://throne.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if th_resp.status_code == 200:
            html2 = th_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            # Format: "{Full Name}'s Throne"
            th_name_m = re.match(r"^(.+?)'s Throne", og_title2, re.IGNORECASE)
            th_name = th_name_m.group(1).strip() if th_name_m else re.sub(r'\s*[-–]\s*Throne.*$', '', og_title2).strip()

            if th_name and th_name.lower() != handle.lower() and "throne" not in th_name.lower():
                findings.append(Finding(
                    kind="identity", source="livestream_intel",
                    title="Throne: @" + handle + " → " + th_name,
                    url="https://throne.com/" + handle,
                    snippet="Throne: handle=" + handle + " name=" + th_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "throne",
                          "value": handle,
                          "real_name": th_name},
                ))
    except Exception:
        pass

    # 3. StreamElements API (keyless! — displayName + country!)
    try:
        se_data = await client.get_json(
            "https://api.streamelements.com/kappa/v2/channels/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(se_data, dict) and se_data.get("displayName"):
            se_name = se_data.get("displayName") or ""
            se_country = se_data.get("country") or ""
            se_followers = se_data.get("followers") or 0

            if se_name and se_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="livestream_intel",
                    title="StreamElements: @" + handle + " → " + se_name
                          + (" (" + se_country + ")" if se_country else ""),
                    url="https://streamelements.com/" + handle,
                    snippet="StreamElements: handle=" + handle
                            + " name=" + se_name
                            + (" country=" + se_country if se_country else "")
                            + (" followers=" + str(se_followers) if se_followers else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "streamelements",
                          "value": handle,
                          "real_name": se_name,
                          "country": se_country},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="livestream_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
