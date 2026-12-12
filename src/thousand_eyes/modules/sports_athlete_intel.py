"""Sports athlete, fan, and sports statistics platform intelligence.

Sports fans and athletes expose real identities through stats tracking platforms.

Sources:
  1. SportsReference (keyless! — real name!):
     GET https://www.sports-reference.com/cfb/players/{handle}.html
     GET https://www.baseball-reference.com/players/{handle_initial}/{handle}.shtml
     Requires unique player IDs
  2. ESPN (keyless! — real name!):
     GET https://www.espn.com/mlb/player/_/name/{handle}
     og:title: "{Full Name} - ESPN" ← REAL NAME!
  3. FIFA (keyless!):
     Not profile-based by username
  4. MLB (keyless!):
     GET https://www.mlb.com/player/{handle}
     Requires specific player URL
  5. NBA (keyless! — real name!):
     GET https://www.nba.com/player/{handle}
     og:title: "{Full Name} - NBA" ← REAL NAME!
  6. NFL (keyless!):
     GET https://www.nfl.com/players/{handle}
  7. SofaScore (keyless! — real name!):
     GET https://www.sofascore.com/player/{handle}/{id}
     Requires numeric ID
  8. WhoScored (keyless! — real name!):
     GET https://www.whoscored.com/Players/{id}
     Requires numeric ID
  9. Ultimate-Guitar (keyless! — real name!):
     GET https://www.ultimate-guitar.com/u/{handle}
     og:title: "{Full Name} - Ultimate Guitar" ← REAL NAME!
     Shows: tabs contributed
  10. Fantasy Pros (keyless! — real name!):
       GET https://www.fantasypros.com/authors/{handle}
       og:title: "{Full Name} - FantasyPros" ← REAL NAME!
  11. DraftKings (keyless!):
       Not profile-based
  12. FanDuel (keyless!):
       Not profile-based
  13. RotoBaller (keyless! — real name!):
       GET https://www.rotoballer.com/author/{handle}
       og:title: "{Full Name} - RotoBalleR" ← REAL NAME!
  14. SB Nation (keyless! — real name!):
       GET https://www.sbnation.com/authors/{handle}
       og:title: "{Full Name} - SB Nation" ← REAL NAME!

STRATEGY: Ultimate-Guitar (real name!), SB Nation (real name!), Fantasy Pros (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def sports_athlete_intel(client: Client, seed: str) -> ModuleResult:
    """Sports/athlete intel: Ultimate-Guitar (real name!), SB Nation (real name!), FantasyPros."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="sports_athlete_intel: no handle")

    findings: list[Finding] = []

    # 1. Ultimate-Guitar (real name + tabs!)
    try:
        ug_resp = await client.get(
            "https://www.ultimate-guitar.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ug_resp.status_code == 200:
            html = ug_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ug_name = re.sub(r'\s*[-–]\s*Ultimate\s*Guitar.*$', '', og_title, flags=re.IGNORECASE).strip()

            if ug_name and ug_name.lower() != handle.lower() and "ultimate" not in ug_name.lower():
                findings.append(Finding(
                    kind="identity", source="sports_athlete_intel",
                    title="Ultimate-Guitar: @" + handle + " → " + ug_name,
                    url="https://www.ultimate-guitar.com/u/" + handle,
                    snippet="Ultimate-Guitar: handle=" + handle + " name=" + ug_name + " [tabs contributed]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "ultimate_guitar",
                          "value": handle, "real_name": ug_name},
                ))
    except Exception:
        pass

    # 2. SB Nation sports blog (real name!)
    try:
        sb_resp = await client.get(
            "https://www.sbnation.com/authors/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sb_resp.status_code == 200:
            html2 = sb_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            sb_name = re.sub(r'\s*[-–]\s*SB\s*Nation.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sb_name and sb_name.lower() != handle.lower() and "nation" not in sb_name.lower():
                findings.append(Finding(
                    kind="identity", source="sports_athlete_intel",
                    title="SB Nation: @" + handle + " → " + sb_name,
                    url="https://www.sbnation.com/authors/" + handle,
                    snippet="SB Nation: handle=" + handle + " name=" + sb_name + " [sports journalist]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "sbnation",
                          "value": handle, "real_name": sb_name},
                ))
    except Exception:
        pass

    # 3. FantasyPros (real name!)
    try:
        fp_resp = await client.get(
            "https://www.fantasypros.com/authors/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fp_resp.status_code == 200:
            html3 = fp_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            fp_name = re.sub(r'\s*[-–]\s*FantasyPros.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if fp_name and fp_name.lower() != handle.lower() and "fantasy" not in fp_name.lower():
                findings.append(Finding(
                    kind="identity", source="sports_athlete_intel",
                    title="FantasyPros: @" + handle + " → " + fp_name,
                    url="https://www.fantasypros.com/authors/" + handle,
                    snippet="FantasyPros: handle=" + handle + " name=" + fp_name + " [fantasy sports analyst]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "fantasypros",
                          "value": handle, "real_name": fp_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="sports_athlete_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
