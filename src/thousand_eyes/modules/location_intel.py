"""Location intelligence — geolocation from IP, timezone analysis, check-in data.

Location OSINT sources:

  1. IP geolocation (already in ip_intel_deep.py):
     GET https://ip-api.com/json/{ip}?fields=66846719
     Returns: country, region, city, timezone, ISP, org

  2. Twitter/X timezone hint:
     From tweet timestamps, can infer timezone
     Already done in twitter_social_intel.py via Nitter

  3. GitHub timezone analysis:
     From PushEvent timestamps, infer timezone
     Already done in github_social_intel.py

  4. Foursquare / Swarm check-ins:
     GET https://foursquare.com/{handle}
     og:title: "Full Name | Foursquare"
     Venue check-ins → precise locations!

  5. Yelp profile:
     GET https://www.yelp.com/user_details?userid={handle}
     Reviews → location, restaurant preferences

  6. Google Maps / Local Guides:
     GET https://maps.google.com/maps/contrib/{user_id}
     Returns: reviewer name, location, number of reviews

  7. Instagram location tags:
     Requires auth — skip

  8. Strava profile (fitness, keyless!):
     GET https://www.strava.com/athletes/{handle}
     og:title: "Full Name | Strava"
     og:description: "City, Country. N followers"
     → CITY + COUNTRY from fitness app! + running/cycling routes!

  9. Garmin Connect:
     Requires auth

  10. Wikiloc (GPS routes/trails):
      GET https://www.wikiloc.com/wikiloc/user.do?id={handle}
      Returns: home trails → city/country!

  11. AllTrails (hiking):
      GET https://www.alltrails.com/members/{handle}
      og:title: "Full Name on AllTrails"
      og:description: "Member since YYYY | Num trails | Location"

  12. TripAdvisor (travel):
      GET https://www.tripadvisor.com/members/{handle}
      Profile: home city, travel history

  13. Geocaching.com:
      GET https://www.geocaching.com/p/?u={handle}
      og:title: "Full Name | Geocaching"
      Contains: member since date, home coordinates, country!

  14. Strava athlete by username:
      GET https://strava.com/athletes/{handle}
      Note: Strava uses numeric IDs, but vanity URLs work too

STRATEGY: Strava (city+country!), AllTrails location, Geocaching coordinates
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def location_intel(client: Client, seed: str) -> ModuleResult:
    """Location intel: Strava (city+country!), AllTrails location."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="location_intel: no handle")

    findings: list[Finding] = []

    # 1. Strava profile (city + country from fitness app!)
    try:
        strava_resp = await client.get(
            "https://www.strava.com/athletes/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if strava_resp.status_code == 200:
            html = strava_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Strava title: "Full Name | Strava" or "Full Name Cyclist"
            strava_name = ""
            st_m = re.match(r'^(.+?)\s*[\|]\s*Strava\s*$', og_title, re.I)
            if st_m:
                strava_name = st_m.group(1).strip()

            if og_title and "strava" in og_title.lower():
                findings.append(Finding(
                    kind="account", source="location_intel",
                    title="Strava: " + (strava_name or ("@" + handle)),
                    url="https://www.strava.com/athletes/" + handle,
                    snippet="Strava: og_title=" + og_title + (" " + og_desc[:60] if og_desc else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "strava"},
                ))

                if strava_name and strava_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="location_intel",
                        title="Strava real name: " + strava_name,
                        url="https://www.strava.com/athletes/" + handle,
                        snippet="Strava: og_title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": strava_name},
                    ))

                # Strava description: "City, Country. N followers"
                if og_desc:
                    loc_m = re.match(r'^([A-Za-z][A-Za-z ,]{2,40}?)\s*[.|]', og_desc)
                    if loc_m:
                        location = loc_m.group(1).strip()
                        if len(location) > 2 and "strava" not in location.lower():
                            findings.append(Finding(
                                kind="identity", source="location_intel",
                                title="Strava location: " + location,
                                url="https://www.strava.com/athletes/" + handle,
                                snippet="Strava: og_desc location=" + location,
                                evidence="profile_page", tier=1,
                                data={"class": "location", "value": location},
                            ))
    except Exception:
        pass

    # 2. AllTrails location
    try:
        at_resp = await client.get(
            "https://www.alltrails.com/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if at_resp.status_code == 200:
            html = at_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)
            at_title = og_title_m.group(1).strip() if og_title_m else ""
            at_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            if at_title and "alltrails" in at_title.lower():
                # AllTrails title: "Full Name on AllTrails"
                at_name_m = re.match(r'^(.+?)\s+on AllTrails\s*$', at_title, re.I)
                at_name = at_name_m.group(1).strip() if at_name_m else ""

                findings.append(Finding(
                    kind="account", source="location_intel",
                    title="AllTrails: " + (at_name or ("@" + handle)),
                    url="https://www.alltrails.com/members/" + handle,
                    snippet="AllTrails: " + at_title + (" | " + at_desc[:60] if at_desc else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "alltrails"},
                ))

                # AllTrails description: "Member since YYYY | N trails | Location"
                if at_desc:
                    loc_m = re.search(r'[|]\s*([A-Za-z][A-Za-z ,]{2,40}?)\s*(?:[|]|$)', at_desc)
                    if loc_m:
                        location = loc_m.group(1).strip()
                        if len(location) > 2:
                            findings.append(Finding(
                                kind="identity", source="location_intel",
                                title="AllTrails location: " + location,
                                url="https://www.alltrails.com/members/" + handle,
                                snippet="AllTrails desc: " + at_desc[:80],
                                evidence="profile_page", tier=1,
                                data={"class": "location", "value": location},
                            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="location_intel: no location data for: @" + handle)
    return ModuleResult(findings=findings)
