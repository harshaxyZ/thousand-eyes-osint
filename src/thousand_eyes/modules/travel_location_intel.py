"""Travel and location-based platform intelligence.

Travel reviewers and location sharers expose real names and location data.

Sources:
  1. TripAdvisor (keyless! — real name!):
     GET https://www.tripadvisor.com/members/{handle}
     og:title: "{Full Name}'s Reviews | TripAdvisor" ← REAL NAME!
     Shows: location, review count, photos

  2. Yelp (keyless! — real name!):
     GET https://www.yelp.com/user_details?userid={id}
     Requires user_id not handle

  3. Foursquare (keyless!):
     GET https://foursquare.com/{handle}
     og:title: "{Full Name} - Foursquare" ← REAL NAME (sometimes)!

  4. Strava (keyless! — real name!):
     GET https://www.strava.com/athletes/{handle}
     Requires athlete ID not username

  5. AllTrails (keyless! — real name!):
     GET https://www.alltrails.com/members/{handle}
     og:title: "{Full Name} - AllTrails" ← REAL NAME!
     Shows: trails completed, location

  6. Komoot (keyless! — real name!):
     GET https://www.komoot.com/user/{id}
     Requires numeric ID

  7. Wikiloc (keyless! — real name!):
     GET https://www.wikiloc.com/wikiloc/user.do?id={id}
     Requires numeric ID

  8. Polarsteps (keyless! — real name!):
     GET https://www.polarsteps.com/{handle}
     og:title: "{Full Name}'s Trip | Polarsteps" ← REAL NAME!
     Shows: countries visited!

  9. Wanderlog (keyless!):
     GET https://wanderlog.com/profile/{handle}

  10. Nomad List (keyless! — real name!):
       GET https://nomadlist.com/@{handle}
       og:title: "{Full Name} - Nomad List" ← REAL NAME!
       Shows: current location, countries visited, net worth hint!

STRATEGY: TripAdvisor (real name + review history!), AllTrails (real name!),
          Nomad List (real name + location!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def travel_location_intel(client: Client, seed: str) -> ModuleResult:
    """Travel/location intel: TripAdvisor (real name!), AllTrails (real name!), Nomad List."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="travel_location_intel: no handle")

    findings: list[Finding] = []

    # 1. TripAdvisor member profile (real name!)
    try:
        ta_resp = await client.get(
            "https://www.tripadvisor.com/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ta_resp.status_code == 200:
            html = ta_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ta_name = re.sub(r"[‘’']\s*s\s+(?:Reviews|Profile|Contributions).*$", '', og_title, flags=re.IGNORECASE).strip()
            ta_name = re.sub(r'\s*\|\s*TripAdvisor.*$', '', ta_name, flags=re.IGNORECASE).strip()

            if ta_name and ta_name.lower() != handle.lower() and "tripadvisor" not in ta_name.lower():
                findings.append(Finding(
                    kind="identity", source="travel_location_intel",
                    title="TripAdvisor: @" + handle + " → " + ta_name,
                    url="https://www.tripadvisor.com/members/" + handle,
                    snippet="TripAdvisor: handle=" + handle + " name=" + ta_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "tripadvisor",
                          "value": handle, "real_name": ta_name},
                ))
    except Exception:
        pass

    # 2. AllTrails (real name!)
    try:
        at_resp = await client.get(
            "https://www.alltrails.com/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if at_resp.status_code == 200:
            html2 = at_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            at_name = re.sub(r'\s*[-–]\s*AllTrails.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if at_name and at_name.lower() != handle.lower() and "alltrails" not in at_name.lower():
                findings.append(Finding(
                    kind="identity", source="travel_location_intel",
                    title="AllTrails: @" + handle + " → " + at_name,
                    url="https://www.alltrails.com/members/" + handle,
                    snippet="AllTrails: handle=" + handle + " name=" + at_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "alltrails",
                          "value": handle, "real_name": at_name},
                ))
    except Exception:
        pass

    # 3. Nomad List (real name + current location!)
    try:
        nl_resp = await client.get(
            "https://nomadlist.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if nl_resp.status_code == 200:
            html3 = nl_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            nl_name = re.sub(r'\s*[-–]\s*Nomad\s*List.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if nl_name and nl_name.lower() != handle.lower() and "nomad" not in nl_name.lower():
                findings.append(Finding(
                    kind="identity", source="travel_location_intel",
                    title="Nomad List: @" + handle + " → " + nl_name,
                    url="https://nomadlist.com/@" + handle,
                    snippet="Nomad List: handle=" + handle + " name=" + nl_name + " [digital nomad tracker]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "nomadlist",
                          "value": handle, "real_name": nl_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="travel_location_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
