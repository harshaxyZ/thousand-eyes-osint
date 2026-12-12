"""Deep gaming platform intelligence — multiple gaming networks.

Gamers often use consistent handles across platforms, and many platforms
require real names or link to real identities.

Sources:
  1. Xbox Live / Gamertag (keyless!):
     GET https://www.xboxgamertag.com/{gamertag}
     Returns: og:title: "{Full Name}" if real name set

     But better: Microsoft Gaming profile:
     GET https://account.xbox.com/en-us/profile?gamertag={handle}
     Requires login

  2. PlayStation Network (keyless!):
     GET https://psnprofiles.com/{handle}
     og:title: "PSN Profile for {handle}" with trophy count + rank

  3. Battle.net (keyless!):
     GET https://www.overbuff.com/players/{handle}
     Returns: Overwatch stats by gamertag

  4. Epic Games (keyless!):
     GET https://tracker.gg/fortnite/profile/epic/{handle}/overview
     Returns: Fortnite stats + real display name!

  5. Valorant (keyless!):
     GET https://tracker.gg/valorant/profile/riot/{handle}/overview
     Returns: stats by gamertag

  6. Apex Legends (keyless!):
     GET https://apex.tracker.gg/apex/profile/origin/{handle}/overview

  7. League of Legends (keyless!):
     GET https://www.op.gg/summoners/{server}/{handle}
     Returns: summoner stats

  8. Steam (keyless! — already in steam arm and gaming_intel.py):
     Already covered

  9. Speedrun.com (keyless!):
     GET https://www.speedrun.com/user/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     (Speedrunners often use real names)

     Speedrun.com API:
     GET https://www.speedrun.com/api/v1/users/{handle}
     Returns: { names: { international, japanese }, location: { country, region }, twitch, hitbox, youtube, twitter }
     Real name + social links!

  10. Nintendo Switch / NSO:
       Not publicly searchable

STRATEGY: Speedrun.com API (name + country + social links!), Epic tracker (display name!), PSN profiles
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def gaming_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Gaming deep intel: Speedrun.com API (name + country + socials!), Epic/Fortnite tracker."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. Speedrun.com API (keyless! — real name + country + social links!)
    try:
        sr_data = await client.get_json(
            "https://www.speedrun.com/api/v1/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(sr_data, dict) and sr_data.get("data"):
            user = sr_data.get("data") or {}
            names = user.get("names") or {}
            sr_name = names.get("international") or ""
            sr_jname = names.get("japanese") or ""
            location = user.get("location") or {}
            country = (location.get("country") or {}).get("names", {}).get("international") or ""
            twitch = (user.get("twitch") or {}).get("uri") or ""
            twitter = (user.get("twitter") or {}).get("uri") or ""
            youtube = (user.get("youtube") or {}).get("uri") or ""

            if sr_name:
                emit = None
                if twitter:
                    twh_m = re.search(r'twitter\.com/([^/?]+)', twitter)
                    if twh_m:
                        emit = {"kind": "handle", "value": twh_m.group(1)}

                findings.append(Finding(
                    kind="identity", source="gaming_deep_intel",
                    title="Speedrun.com: @" + handle + " → " + sr_name
                          + (" (" + country + ")" if country else ""),
                    url="https://www.speedrun.com/user/" + handle,
                    snippet="Speedrun: handle=" + handle
                            + " name=" + sr_name
                            + (" country=" + country if country else "")
                            + (" twitch=" + twitch[:30] if twitch else "")
                            + (" twitter=" + twitter[:30] if twitter else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "speedrun.com",
                          "value": handle,
                          "real_name": sr_name,
                          "country": country},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 2. PSNProfiles (trophy stats)
    try:
        psn_resp = await client.get(
            "https://psnprofiles.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if psn_resp.status_code == 200:
            html = psn_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""

            if og_title and "PSN" not in og_title.upper() and og_title.lower() != handle.lower():
                # sometimes they put real name when trophy level is high
                findings.append(Finding(
                    kind="signal", source="gaming_deep_intel",
                    title="PSN: " + handle + " — " + og_title,
                    url="https://psnprofiles.com/" + handle,
                    snippet="PSNProfiles: handle=" + handle + " title=" + og_title,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "psn",
                          "value": handle},
                ))
    except Exception:
        pass

    # 3. Tracker.gg Fortnite (Epic display name!)
    try:
        epic_resp = await client.get(
            "https://fortnitetracker.com/profile/all/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if epic_resp.status_code == 200:
            html2 = epic_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""

            if og_title2 and "Fortnite" not in og_title2:
                fn_name = og_title2.replace("'s Profile", "").strip()
                if fn_name and fn_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="gaming_deep_intel",
                        title="Fortnite: @" + handle + " → " + fn_name,
                        url="https://fortnitetracker.com/profile/all/" + handle,
                        snippet="Fortnite tracker: handle=" + handle + " name=" + fn_name,
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "fortnite",
                              "value": handle,
                              "display_name": fn_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gaming_deep_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
