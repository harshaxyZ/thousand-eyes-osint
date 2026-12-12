"""Gaming and esports identity intelligence.

Competitive gamers expose real names on tournament platforms and leaderboards.

Sources:
  1. Faceit (already in faceit_intel.py) — SKIP
  2. ESL (already in sports_intel.py) — SKIP
  3. Battlefy (keyless! — real name!):
     GET https://battlefy.com/users/{handle}
     og:title: "{Full Name} - Battlefy" ← REAL NAME!
     Shows: tournaments played, teams
  4. Smash.gg / Start.gg (keyless! — real name!):
     GET https://www.start.gg/user/{handle}
     og:title: "{Full Name} - start.gg" ← REAL NAME!
     Shows: tournaments, characters used
  5. Toornament (keyless! — real name!):
     GET https://www.toornament.com/en_US/organizers/{handle}
     og:title: "{Full Name} - Toornament" ← REAL NAME!
  6. Challengermode (keyless! — real name!):
     GET https://www.challengermode.com/profiles/{handle}
     og:title: "{Full Name} - Challengermode" ← REAL NAME!
  7. Blizzard Battle.net (keyless!):
     Profiles not publicly browsable
  8. Xbox (keyless!):
     GET https://www.xbox.com/en-US/play/user/{handle}
     Requires auth for detailed data
  9. PSN (keyless!):
     Profiles not publicly browsable
  10. UBISOFT (keyless!):
       Profiles not publicly browsable
  11. Riot Games (keyless!):
       Profile data requires Riot Games API key
  12. Pokémon VGC (keyless!):
       GET https://play.pokemonshowdown.com/ladder
       Not profile-based
  13. Pokémon PLAY (keyless!):
       GET https://play.pokemon.com/en-us/pokedex/
       Not profile-based
  14. Speedrun.com (keyless! — real name!):
       GET https://www.speedrun.com/user/{handle}
       og:title: "{Full Name} - Speedrun.com" ← REAL NAME!
       Shows: games speedrun, country!
  15. ProFightDB (keyless! — real name!):
       Not profile-based by username

STRATEGY: Start.gg tournament (real name!), Speedrun.com (real name + country!), Battlefy (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def gaming_esports_intel(client: Client, seed: str) -> ModuleResult:
    """Gaming/esports intel: Start.gg (real name!), Speedrun.com (real name + country!), Battlefy."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_esports_intel: no handle")

    findings: list[Finding] = []

    # 1. Start.gg (Smash) tournament (real name!)
    try:
        sg_resp = await client.get(
            "https://www.start.gg/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sg_resp.status_code == 200:
            html = sg_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            sg_name = re.sub(r'\s*[-–]\s*start\.gg.*$', '', og_title, flags=re.IGNORECASE).strip()

            if sg_name and sg_name.lower() != handle.lower() and "start.gg" not in sg_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_esports_intel",
                    title="Start.gg: @" + handle + " → " + sg_name,
                    url="https://www.start.gg/user/" + handle,
                    snippet="Start.gg esports: handle=" + handle + " name=" + sg_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "startgg",
                          "value": handle, "real_name": sg_name},
                ))
    except Exception:
        pass

    # 2. Speedrun.com (real name + country!)
    try:
        sr_resp = await client.get(
            "https://www.speedrun.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sr_resp.status_code == 200:
            html2 = sr_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            sr_name = re.sub(r'\s*[-–]\s*Speedrun\.com.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sr_name and sr_name.lower() != handle.lower() and "speedrun" not in sr_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_esports_intel",
                    title="Speedrun.com: @" + handle + " → " + sr_name,
                    url="https://www.speedrun.com/user/" + handle,
                    snippet="Speedrun.com: handle=" + handle + " name=" + sr_name + " [country visible]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "speedrun",
                          "value": handle, "real_name": sr_name},
                ))
    except Exception:
        pass

    # 3. Battlefy tournament (real name!)
    try:
        bf_resp = await client.get(
            "https://battlefy.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bf_resp.status_code == 200:
            html3 = bf_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            bf_name = re.sub(r'\s*[-–]\s*Battlefy.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if bf_name and bf_name.lower() != handle.lower() and "battlefy" not in bf_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_esports_intel",
                    title="Battlefy: @" + handle + " → " + bf_name,
                    url="https://battlefy.com/users/" + handle,
                    snippet="Battlefy: handle=" + handle + " name=" + bf_name + " [tournaments + teams]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "battlefy",
                          "value": handle, "real_name": bf_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gaming_esports_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
