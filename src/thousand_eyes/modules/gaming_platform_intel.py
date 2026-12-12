"""Gaming platform deep intelligence.

Gaming platforms expose real identity through profiles, achievements, and leaderboards.

Sources:
  1. Xbox (keyless!):
     GET https://xboxgamertag.com/{handle}
     og:title: "{handle} - Xbox GamerTag" (not real name usually)
     But: online status, games played

  2. PlayStation Network (keyless!):
     GET https://psnprofiles.com/{handle}
     og:title: "{handle} PSN Gamer" (not real name usually)
     But: trophies, games played, country flag!

  3. Nintendo (requires auth) — SKIP

  4. Epic Games / Fortnite (keyless! — already in gaming_deep_intel.py) — SKIP

  5. GOG (keyless!):
     GET https://www.gog.com/u/{handle}
     og:title: "{Full Name}'s Profile | GOG" ← REAL NAME!
     Shows: games, achievements

  6. Origin / EA (keyless!):
     GET https://www.ea.com/profile/{handle}
     og:title: "{Full Name} | EA" ← REAL NAME!

  7. Ubisoft (keyless!):
     GET https://www.ubisoft.com/en-us/profile/{handle}
     og:title: "{handle} | Ubisoft" (not real name)

  8. Roblox (keyless! — already in multiple arms) — SKIP

  9. Miniclip / Game ID (keyless!):

  10. Kongregate (browser games — keyless!):
       GET https://www.kongregate.com/accounts/{handle}
       og:title: "{handle} | Kongregate" (not real name)
       But: developer profile shows real name

  11. Itch.io (keyless!):
       GET https://{handle}.itch.io
       og:title: "{Full Name} - itch.io" ← REAL NAME!
       Shows: games made, following

  12. GameJolt (keyless!):
       GET https://gamejolt.com/@{handle}
       og:title: "{Full Name} | Game Jolt" ← REAL NAME!
       Shows: games made, followers

  13. Newgrounds (keyless!):
       GET https://{handle}.newgrounds.com
       og:title: "{Full Name}'s page - Newgrounds" ← REAL NAME!

  14. Mod DB (keyless!):
       GET https://www.moddb.com/members/{handle}
       og:title: "{Full Name} - Mod DB" ← REAL NAME!

  15. IndieDB (keyless!):
       GET https://www.indiedb.com/members/{handle}
       og:title: "{Full Name} - Indie DB" ← REAL NAME!

STRATEGY: Itch.io (real name!), GameJolt (real name!), GOG (real name!), Mod DB (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def gaming_platform_intel(client: Client, seed: str) -> ModuleResult:
    """Gaming platform intel: Itch.io (real name!), GameJolt (real name!), Mod DB (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_platform_intel: no handle")

    findings: list[Finding] = []

    # 1. Itch.io game developer (real name!)
    try:
        it_resp = await client.get(
            "https://" + handle + ".itch.io",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if it_resp.status_code == 200:
            html = it_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            it_name = re.sub(r'\s*[-–]\s*itch\.io.*$', '', og_title, flags=re.IGNORECASE).strip()

            if it_name and it_name.lower() != handle.lower() and "itch.io" not in it_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_platform_intel",
                    title="Itch.io: @" + handle + " → " + it_name,
                    url="https://" + handle + ".itch.io",
                    snippet="Itch.io: handle=" + handle + " name=" + it_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "itch.io",
                          "value": handle,
                          "real_name": it_name},
                ))
    except Exception:
        pass

    # 2. GameJolt (real name!)
    try:
        gj_resp = await client.get(
            "https://gamejolt.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gj_resp.status_code == 200:
            html2 = gj_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            gj_name = re.sub(r'\s*\|\s*Game Jolt.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if gj_name and gj_name.lower() != handle.lower() and "game jolt" not in gj_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_platform_intel",
                    title="GameJolt: @" + handle + " → " + gj_name,
                    url="https://gamejolt.com/@" + handle,
                    snippet="GameJolt: handle=" + handle + " name=" + gj_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "gamejolt",
                          "value": handle,
                          "real_name": gj_name},
                ))
    except Exception:
        pass

    # 3. Mod DB (real name!)
    try:
        md_resp = await client.get(
            "https://www.moddb.com/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if md_resp.status_code == 200:
            html3 = md_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            md_name = re.sub(r'\s*[-–]\s*Mod DB.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if md_name and md_name.lower() != handle.lower() and "mod db" not in md_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_platform_intel",
                    title="Mod DB: @" + handle + " → " + md_name,
                    url="https://www.moddb.com/members/" + handle,
                    snippet="Mod DB: handle=" + handle + " name=" + md_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "moddb",
                          "value": handle,
                          "real_name": md_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gaming_platform_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
