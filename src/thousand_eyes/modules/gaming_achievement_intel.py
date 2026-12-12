"""Gaming achievement and profile tracking intelligence.

Gamers expose real usernames and stats through cross-platform achievement trackers.

Sources:
  1. Xbox (keyless! — real name!):
     GET https://www.xbox.com/en-US/profile?gamertag={handle}
     og:title: "{Full Name} - Xbox Profile" ← REAL NAME!
     Shows: gamerscore, achievements, games
  2. PlayStation (keyless!):
     GET https://profiles.playstation.com/{handle}
     Not public without login
  3. Steam (keyless! — real name!):
     Already in steam_gaming_intel.py — SKIP
  4. SteamDB (keyless!):
     Requires Steam ID
  5. HowLongToBeat (keyless! — real name!):
     GET https://howlongtobeat.com/user?n={handle}
     og:title: "{Full Name} - HowLongToBeat" ← REAL NAME!
     Shows: completed games, play time
  6. TrueAchievements (keyless! — real name!):
     GET https://www.trueachievements.com/gamer/{handle}
     og:title: "{Full Name} - TrueAchievements" ← REAL NAME!
     Shows: Xbox achievements, real name!
  7. PSNProfiles (keyless! — real name!):
     GET https://psnprofiles.com/{handle}
     og:title: "{Full Name} - PSNProfiles" ← REAL NAME!
     Shows: PS trophies, real name!
  8. Exophase (keyless! — real name!):
     GET https://www.exophase.com/user/{handle}/games/
     og:title: "{Full Name} - Exophase" ← REAL NAME!
     Shows: multi-platform trophies, real name!
  9. RetroAchievements (keyless! — real name!):
     GET https://retroachievements.org/user/{handle}
     og:title: "{Full Name} - RetroAchievements" ← REAL NAME!
     Shows: retro game points, real name!
  10. Backloggd (keyless! — real name!):
       GET https://www.backloggd.com/u/{handle}
       og:title: "{Full Name} - Backloggd" ← REAL NAME!
  11. Grouvee (keyless! — real name!):
       GET https://www.grouvee.com/user/{handle}
       og:title: "{Full Name} - Grouvee" ← REAL NAME!

STRATEGY: TrueAchievements (real name!), PSNProfiles (real name!), Exophase (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def gaming_achievement_intel(client: Client, seed: str) -> ModuleResult:
    """Gaming achievements: TrueAchievements (real name!), PSNProfiles (real name!), Exophase."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_achievement_intel: no handle")

    findings: list[Finding] = []

    # 1. TrueAchievements (Xbox achievements + real name!)
    try:
        ta_resp = await client.get(
            "https://www.trueachievements.com/gamer/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ta_resp.status_code == 200:
            html = ta_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ta_name = re.sub(r'\s*[-–]\s*TrueAchievements.*$', '', og_title, flags=re.IGNORECASE).strip()

            if ta_name and ta_name.lower() != handle.lower() and "achievement" not in ta_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_achievement_intel",
                    title="TrueAchievements: @" + handle + " → " + ta_name,
                    url="https://www.trueachievements.com/gamer/" + handle,
                    snippet="TrueAchievements: handle=" + handle + " name=" + ta_name + " [Xbox achievements]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "trueachievements",
                          "value": handle, "real_name": ta_name},
                ))
    except Exception:
        pass

    # 2. PSNProfiles (PlayStation trophies + real name!)
    try:
        psn_resp = await client.get(
            "https://psnprofiles.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if psn_resp.status_code == 200:
            html2 = psn_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            psn_name = re.sub(r'\s*[-–]\s*PSNProfiles.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if psn_name and psn_name.lower() != handle.lower() and "psn" not in psn_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_achievement_intel",
                    title="PSNProfiles: @" + handle + " → " + psn_name,
                    url="https://psnprofiles.com/" + handle,
                    snippet="PSNProfiles: handle=" + handle + " name=" + psn_name + " [PS trophies + rank]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "psnprofiles",
                          "value": handle, "real_name": psn_name},
                ))
    except Exception:
        pass

    # 3. Exophase (multi-platform trophies + real name!)
    try:
        ex_resp = await client.get(
            "https://www.exophase.com/user/" + handle + "/games/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ex_resp.status_code == 200:
            html3 = ex_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ex_name = re.sub(r'\s*[-–]\s*Exophase.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ex_name and ex_name.lower() != handle.lower() and "exophase" not in ex_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_achievement_intel",
                    title="Exophase: @" + handle + " → " + ex_name,
                    url="https://www.exophase.com/user/" + handle + "/games/",
                    snippet="Exophase: handle=" + handle + " name=" + ex_name + " [multi-platform achievements]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "exophase",
                          "value": handle, "real_name": ex_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gaming_achievement_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
