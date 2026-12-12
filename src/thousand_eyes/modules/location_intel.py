"""Location-based service intelligence — Foursquare, Yelp reviews, Strava, Komoot, etc.

Location services reveal: home city, work area, frequent locations, activity patterns.

Sources:
  1. Foursquare/Swarm (keyless!):
     GET https://foursquare.com/{handle}
     og:title: "{Full Name} | Foursquare"  ← REAL NAME!
     og:description: "{city}" sometimes

  2. Strava (keyless! for public athletes):
     GET https://www.strava.com/athletes/{handle}
     og:title: "{Full Name} - Strava Athlete"  ← REAL NAME!
     og:description: "{city}" sometimes
     NOTE: Strava uses numeric IDs. Try handle as vanity URL:
     GET https://www.strava.com/athletes/{handle}

     Better: Strava profile search:
     GET https://www.strava.com/api/v3/athletes/search?q={handle}
     (requires API key)

     But og: tags on public profile work if handle is known:
     Strava uses numeric ID in URL — try og: on handle page (may redirect)

  3. Wikiloc (outdoor routes):
     GET https://www.wikiloc.com/wikiloc/user.do?id={id}
     Requires knowing numeric ID

  4. AllTrails (keyless!):
     GET https://www.alltrails.com/members/{handle}
     og:title: "{Full Name} | AllTrails"  ← REAL NAME!
     og:description: "{trail count}, {location}" sometimes

  5. Fitbit (privacy enforced) — SKIP

  6. Garmin Connect (privacy enforced) — SKIP

  7. Peloton (keyless!):
     GET https://members.onepeloton.com/members/{handle}/overview
     NOT publicly accessible without login

  8. Strava athlete search:
     GET https://www.strava.com/athletes/{handle}
     This actually works for vanity URLs set by users!

  9. Komoot (outdoor planning):
     GET https://www.komoot.com/user/{id}
     Needs numeric ID, not useful

  10. Yelp Elite (reviewer profile):
       GET https://www.yelp.com/user_details?userid={id}
       Needs numeric ID

       BUT: search by username is possible:
       GET https://www.yelp.com/user_details_reviews_self?userid={handle}
       If handle = yelp username

  11. Tripadvisor (keyless!):
       GET https://www.tripadvisor.com/members/{handle}
       og:title: "{handle} | Tripadvisor"
       og:description: sometimes has real name and location!

  12. Meetup (keyless!):
       GET https://www.meetup.com/members/{id}/
       Needs numeric ID — not useful without it

  13. Eventbrite (keyless!):
       GET https://www.eventbrite.com/u/{handle}/
       og: profile

STRATEGY: AllTrails (real name!), Foursquare (real name + city!), TripAdvisor (name + location!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def location_intel(client: Client, seed: str) -> ModuleResult:
    """Location intel: AllTrails (real name!), Foursquare (name + city!), TripAdvisor, Strava."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="location_intel: no handle")

    findings: list[Finding] = []

    # 1. AllTrails (keyless! og:title has REAL NAME!)
    try:
        at_resp = await client.get(
            "https://www.alltrails.com/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if at_resp.status_code == 200:
            html = at_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "AllTrails" in og_title:
                # Format: "{Full Name} | AllTrails"
                at_name = og_title.replace("| AllTrails", "").strip()
                if at_name and at_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="location_intel",
                        title="AllTrails: " + at_name + " (@" + handle + ")",
                        url="https://www.alltrails.com/members/" + handle,
                        snippet="AllTrails: name=" + at_name
                                + (" desc=" + og_desc[:40] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "alltrails",
                              "value": handle,
                              "real_name": at_name},
                    ))
    except Exception:
        pass

    # 2. Foursquare (og:title has REAL NAME!)
    try:
        fsq_resp = await client.get(
            "https://foursquare.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fsq_resp.status_code == 200:
            html2 = fsq_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""
            og_desc2 = desc_m2.group(1).strip() if desc_m2 else ""

            if og_title2 and "Foursquare" in og_title2:
                # Format: "{Full Name} | Foursquare"
                fsq_name = og_title2.replace("| Foursquare", "").strip()
                if fsq_name and fsq_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="location_intel",
                        title="Foursquare: " + fsq_name + " (@" + handle + ")",
                        url="https://foursquare.com/" + handle,
                        snippet="Foursquare: name=" + fsq_name
                                + (" city=" + og_desc2[:40] if og_desc2 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "foursquare",
                              "value": handle,
                              "real_name": fsq_name},
                    ))
    except Exception:
        pass

    # 3. TripAdvisor member profile
    try:
        ta_resp = await client.get(
            "https://www.tripadvisor.com/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ta_resp.status_code == 200:
            html3 = ta_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""
            og_desc3 = desc_m3.group(1).strip() if desc_m3 else ""

            if og_title3 and "Tripadvisor" in og_title3:
                ta_name = og_title3.replace("| Tripadvisor", "").strip()
                if ta_name:
                    findings.append(Finding(
                        kind="signal", source="location_intel",
                        title="TripAdvisor: " + ta_name,
                        url="https://www.tripadvisor.com/members/" + handle,
                        snippet="TripAdvisor: handle=" + handle
                                + (" name=" + ta_name if ta_name != handle else "")
                                + (" desc=" + og_desc3[:40] if og_desc3 else ""),
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "tripadvisor", "value": handle},
                    ))
    except Exception:
        pass

    # 4. Strava vanity URL (athlete with set username)
    try:
        strava_resp = await client.get(
            "https://www.strava.com/athletes/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if strava_resp.status_code == 200:
            html4 = strava_resp.text
            title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            desc_m4 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = title_m4.group(1).strip() if title_m4 else ""
            og_desc4 = desc_m4.group(1).strip() if desc_m4 else ""

            if og_title4 and "Strava" in og_title4:
                # Format: "{Full Name} - Strava Athlete"
                strava_name = og_title4.replace("- Strava Athlete", "").replace("| Strava", "").strip()
                if strava_name and len(strava_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="location_intel",
                        title="Strava: " + strava_name + " (@" + handle + ")",
                        url="https://www.strava.com/athletes/" + handle,
                        snippet="Strava: name=" + strava_name
                                + (" desc=" + og_desc4[:40] if og_desc4 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "strava",
                              "value": handle,
                              "real_name": strava_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="location_intel: no location data for @" + handle)
    return ModuleResult(findings=findings)
