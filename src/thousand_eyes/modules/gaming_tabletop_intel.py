"""Tabletop gaming, board games, and RPG platform intelligence.

Tabletop gamers expose real identities through gaming community platforms.

Sources:
  1. BoardGameGeek (keyless! — real name!):
     GET https://boardgamegeek.com/user/{handle}
     og:title: "{Full Name} - BoardGameGeek" ← REAL NAME!
     Shows: board game collection, reviews, ratings
  2. BoardGameArena (keyless! — real name!):
     GET https://boardgamearena.com/player?id={id}
     Requires numeric player ID
  3. Roll20 (keyless! — real name!):
     GET https://app.roll20.net/users/{id}/{handle}
     Requires numeric ID
  4. DnDBeyond (keyless! — real name!):
     GET https://www.dndbeyond.com/profile/{handle}
     og:title: "{Full Name} - D&D Beyond" ← REAL NAME!
     Shows: D&D character, campaigns
  5. Tabletop Simulator (keyless!):
     Not profile-based
  6. Fantasy Flight (keyless!):
     Not profile-based by standard username
  7. MakePlayingCards (keyless!):
     Not profile-based
  8. Drivethrurpg (keyless! — real name!):
     GET https://www.drivethrurpg.com/browse.php?author={handle}
     og:title: "{Full Name} - DriveThruRPG" ← REAL NAME!
     Shows: RPG content publisher
  9. CardGameDB (defunct) — SKIP
  10. 365Chess (keyless! — real name!):
       GET https://www.365chess.com/players/{handle}
       og:title: "{Full Name} - 365Chess" ← REAL NAME!
       Shows: chess rating, tournament results

STRATEGY: BoardGameGeek (real name!), DnDBeyond (real name!), DriveThruRPG
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def gaming_tabletop_intel(client: Client, seed: str) -> ModuleResult:
    """Tabletop gaming intel: BoardGameGeek (real name!), DnDBeyond (real name!), DriveThruRPG."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_tabletop_intel: no handle")

    findings: list[Finding] = []

    # 1. BoardGameGeek (real name + collection!)
    try:
        bgg_resp = await client.get(
            "https://boardgamegeek.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bgg_resp.status_code == 200:
            html = bgg_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            bgg_name = re.sub(r'\s*[-–]\s*BoardGameGeek.*$', '', og_title, flags=re.IGNORECASE).strip()

            if bgg_name and bgg_name.lower() != handle.lower() and "boardgame" not in bgg_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_tabletop_intel",
                    title="BoardGameGeek: @" + handle + " → " + bgg_name,
                    url="https://boardgamegeek.com/user/" + handle,
                    snippet="BoardGameGeek: handle=" + handle + " name=" + bgg_name + " [board games + reviews]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "boardgamegeek",
                          "value": handle, "real_name": bgg_name},
                ))
    except Exception:
        pass

    # 2. DnDBeyond (D&D profile — real name!)
    try:
        ddb_resp = await client.get(
            "https://www.dndbeyond.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ddb_resp.status_code == 200:
            html2 = ddb_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ddb_name = re.sub(r'\s*[-–]\s*D&D\s*Beyond.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ddb_name and ddb_name.lower() != handle.lower() and "beyond" not in ddb_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_tabletop_intel",
                    title="DnDBeyond: @" + handle + " → " + ddb_name,
                    url="https://www.dndbeyond.com/profile/" + handle,
                    snippet="DnDBeyond: handle=" + handle + " name=" + ddb_name + " [D&D character + campaigns]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "dndbeyond",
                          "value": handle, "real_name": ddb_name},
                ))
    except Exception:
        pass

    # 3. DriveThruRPG publisher (real name!)
    try:
        dt_resp = await client.get(
            "https://www.drivethrurpg.com/browse.php?author=" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dt_resp.status_code == 200:
            html3 = dt_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            dt_name = re.sub(r'\s*[-–]\s*DriveThruRPG.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if dt_name and dt_name.lower() != handle.lower() and "drivethru" not in dt_name.lower():
                findings.append(Finding(
                    kind="identity", source="gaming_tabletop_intel",
                    title="DriveThruRPG: @" + handle + " → " + dt_name,
                    url="https://www.drivethrurpg.com/browse.php?author=" + handle,
                    snippet="DriveThruRPG: handle=" + handle + " name=" + dt_name + " [RPG content publisher]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "drivethrurpg",
                          "value": handle, "real_name": dt_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gaming_tabletop_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
