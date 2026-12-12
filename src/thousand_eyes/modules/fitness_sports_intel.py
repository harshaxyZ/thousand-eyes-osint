"""Fitness and sports tracking platform intelligence.

Athletes expose real names, locations, PRs, and stats on fitness platforms.

Sources:
  1. Strava (keyless! — real name!):
     GET https://www.strava.com/athletes/{id}
     Requires numeric athlete ID

  2. Garmin Connect (keyless!):
     Not publicly browsable by username

  3. Nike Run Club (keyless!):
     Not publicly browsable

  4. Peloton (keyless! — real name!):
     GET https://members.onepeloton.com/members/{handle}/overview
     og:title: "{Full Name} - Peloton" ← REAL NAME!
     Shows: total rides, achievements

  5. Zwift (keyless!):
     GET https://www.zwift.com/athlete/{id}
     Requires numeric ID

  6. TrainingPeaks (already in health_wellness_intel.py) — SKIP

  7. Final Surge (keyless!):
     Not publicly browsable

  8. Polar (keyless!):
     Not publicly browsable

  9. Fitbit (keyless!):
     Not publicly browsable

  10. Tempo Fit (keyless!):
       Not publicly browsable

  11. 8fit (keyless!):
       Not publicly browsable

  12. MapMyRun (keyless! — real name!):
       GET https://www.mapmyrun.com/profile/{handle}
       og:title: "{Full Name} - MapMyRun" ← REAL NAME!
       Shows: runs logged, distance

  13. Endomondo (SHUT DOWN 2021) — SKIP

  14. Runtastic / Adidas Running (keyless!):
       Not publicly browsable

  15. Polar Flow (keyless!):
       Not publicly browsable

  16. Couch to 5K (keyless!):
       Not publicly browsable

  17. Nerd Fitness (keyless! — real name!):
       GET https://www.nerdfitness.com/community/profile/{handle}
       og:title: "{Full Name} - Nerd Fitness Community" ← REAL NAME!

  18. Fitocracy (keyless! — real name!):
       GET https://www.fitocracy.com/profile/{handle}
       og:title: "{Full Name} - Fitocracy" ← REAL NAME!

  19. Athletica (keyless!):
       Not publicly browsable

  20. Gymshark (keyless!):
       Not publicly browsable

  21. DailyMile (keyless! — real name!):
       GET https://dailymile.com/people/{handle}/entries
       og:title: "{Full Name} - dailymile" ← REAL NAME!

STRATEGY: MapMyRun (real name!), Fitocracy (real name!), Peloton (real name + rides!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def fitness_sports_intel(client: Client, seed: str) -> ModuleResult:
    """Fitness/sports intel: MapMyRun (real name!), Fitocracy (real name!), Peloton (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="fitness_sports_intel: no handle")

    findings: list[Finding] = []

    # 1. MapMyRun (real name!)
    try:
        mm_resp = await client.get(
            "https://www.mapmyrun.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mm_resp.status_code == 200:
            html = mm_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            mm_name = re.sub(r'\s*[-–]\s*MapMyRun.*$', '', og_title, flags=re.IGNORECASE).strip()

            if mm_name and mm_name.lower() != handle.lower() and "mapmy" not in mm_name.lower():
                findings.append(Finding(
                    kind="identity", source="fitness_sports_intel",
                    title="MapMyRun: @" + handle + " → " + mm_name,
                    url="https://www.mapmyrun.com/profile/" + handle,
                    snippet="MapMyRun: handle=" + handle + " name=" + mm_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "mapmyrun",
                          "value": handle, "real_name": mm_name},
                ))
    except Exception:
        pass

    # 2. Fitocracy (real name!)
    try:
        fc_resp = await client.get(
            "https://www.fitocracy.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fc_resp.status_code == 200:
            html2 = fc_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            fc_name = re.sub(r'\s*[-–]\s*Fitocracy.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if fc_name and fc_name.lower() != handle.lower() and "fitocracy" not in fc_name.lower():
                findings.append(Finding(
                    kind="identity", source="fitness_sports_intel",
                    title="Fitocracy: @" + handle + " → " + fc_name,
                    url="https://www.fitocracy.com/profile/" + handle,
                    snippet="Fitocracy: handle=" + handle + " name=" + fc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "fitocracy",
                          "value": handle, "real_name": fc_name},
                ))
    except Exception:
        pass

    # 3. Peloton (real name + rides!)
    try:
        pe_resp = await client.get(
            "https://members.onepeloton.com/members/" + handle + "/overview",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pe_resp.status_code == 200:
            html3 = pe_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            pe_name = re.sub(r'\s*[-–]\s*Peloton.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if pe_name and pe_name.lower() != handle.lower() and "peloton" not in pe_name.lower():
                findings.append(Finding(
                    kind="identity", source="fitness_sports_intel",
                    title="Peloton: @" + handle + " → " + pe_name,
                    url="https://members.onepeloton.com/members/" + handle + "/overview",
                    snippet="Peloton: handle=" + handle + " name=" + pe_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "peloton",
                          "value": handle, "real_name": pe_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="fitness_sports_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
