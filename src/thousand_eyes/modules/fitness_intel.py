"""Fitness and health tracking platform intelligence.

Fitness apps share activity data publicly, revealing location patterns,
real names, and social connections.

Sources:
  1. Strava (keyless! athletes API):
     GET https://www.strava.com/athletes/{id}
     Strava profile pages show real name + location + run/ride stats
     But requires athlete ID (not handle)

     Strava handle search:
     GET https://www.strava.com/athletes/search?text={handle}
     Returns athlete suggestions with names!

  2. Garmin Connect (keyless!):
     GET https://connect.garmin.com/modern/profile/{handle}
     Requires Garmin login — SKIP

  3. MapMyRun / MapMyFitness (keyless!):
     GET https://www.mapmyfitness.com/profile/{handle}/
     og:title: "{Full Name} - MapMyFitness" ← REAL NAME!
     Shows: total workouts, total miles

  4. Endomondo (shutdown) — SKIP

  5. Fitbit (requires auth) — SKIP

  6. Nike Run Club (no public profiles) — SKIP

  7. Runkeeper (keyless!):
     GET https://runkeeper.com/user/{handle}/profile
     og:title: "{Full Name}'s Profile | RunKeeper" ← REAL NAME!

  8. Polar Flow (keyless!):
     GET https://flow.polar.com/training/profiles/{handle}
     Requires account — SKIP

  9. Zwift (keyless!):
     GET https://www.zwiftpower.com/profile.php?z={id}
     Requires Zwift ID

  10. Peloton (keyless! — already in sports_intel.py) — SKIP

  11. MyFitnessPal (keyless!):
       GET https://www.myfitnesspal.com/profile/{handle}
       og:title: "{handle} | MyFitnessPal" (not real name usually)
       But: food diary entries reveal meal patterns, weight goals!

  12. Cronometer (nutrition — keyless!):
       No public profiles

  13. MacroFactor / LoseIt (no public profiles) — SKIP

  14. AllTrails (hiking — keyless!):
       GET https://www.alltrails.com/members/{handle}
       og:title: "{Full Name} | AllTrails" ← REAL NAME!
       Reveals hiking trails → LOCATION!

STRATEGY: MapMyFitness (real name!), Runkeeper (real name!), AllTrails (real name + location!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def fitness_intel(client: Client, seed: str) -> ModuleResult:
    """Fitness intel: MapMyFitness (real name!), Runkeeper (real name!), AllTrails (name + location!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="fitness_intel: no handle")

    findings: list[Finding] = []

    # 1. AllTrails (real name + location from hike history!)
    try:
        at_resp = await client.get(
            "https://www.alltrails.com/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if at_resp.status_code == 200:
            html = at_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            at_name = re.sub(r'\s*\|\s*AllTrails.*$', '', og_title, flags=re.IGNORECASE).strip()

            if at_name and at_name.lower() != handle.lower() and "alltrails" not in at_name.lower():
                findings.append(Finding(
                    kind="identity", source="fitness_intel",
                    title="AllTrails: @" + handle + " → " + at_name,
                    url="https://www.alltrails.com/members/" + handle,
                    snippet="AllTrails: handle=" + handle
                            + " name=" + at_name
                            + (" desc=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "alltrails",
                          "value": handle,
                          "real_name": at_name},
                ))
    except Exception:
        pass

    # 2. Runkeeper (real name!)
    try:
        rk_resp = await client.get(
            "https://runkeeper.com/user/" + handle + "/profile",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rk_resp.status_code == 200:
            html2 = rk_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            rk_name = re.sub(r"'s Profile.*$", '', og_title2, flags=re.IGNORECASE).strip()
            rk_name = re.sub(r'\s*\|\s*RunKeeper.*$', '', rk_name, flags=re.IGNORECASE).strip()

            if rk_name and rk_name.lower() != handle.lower() and "runkeeper" not in rk_name.lower():
                findings.append(Finding(
                    kind="identity", source="fitness_intel",
                    title="Runkeeper: @" + handle + " → " + rk_name,
                    url="https://runkeeper.com/user/" + handle + "/profile",
                    snippet="Runkeeper: handle=" + handle + " name=" + rk_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "runkeeper",
                          "value": handle,
                          "real_name": rk_name},
                ))
    except Exception:
        pass

    # 3. MapMyFitness (real name!)
    try:
        mmf_resp = await client.get(
            "https://www.mapmyfitness.com/profile/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mmf_resp.status_code == 200:
            html3 = mmf_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            mmf_name = re.sub(r'\s*[-–]\s*(MapMyFitness|MapMyRun).*$', '', og_title3, flags=re.IGNORECASE).strip()

            if mmf_name and mmf_name.lower() != handle.lower() and "map" not in mmf_name.lower():
                findings.append(Finding(
                    kind="identity", source="fitness_intel",
                    title="MapMyFitness: @" + handle + " → " + mmf_name,
                    url="https://www.mapmyfitness.com/profile/" + handle + "/",
                    snippet="MapMyFitness: handle=" + handle + " name=" + mmf_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "mapmyfitness",
                          "value": handle,
                          "real_name": mmf_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="fitness_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
