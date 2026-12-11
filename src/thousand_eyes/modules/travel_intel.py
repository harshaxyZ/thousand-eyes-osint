"""Travel/location intelligence — travel platform profiles reveal location history.

Travel and location platforms reveal where someone has been or lives:

  1. TripAdvisor (keyless!):
     GET https://www.tripadvisor.com/members-search?searchType=community&searchText={handle}
     Returns: member profiles with home location!

     Member profile:
     GET https://www.tripadvisor.com/members/{handle}
     og:title: "{Full Name} | TripAdvisor"

  2. Airbnb host profile (keyless!):
     GET https://www.airbnb.com/users/show/{id}
     Requires numeric ID

     But search:
     GET https://www.airbnb.com/users/show/{handle} (sometimes works)

  3. Couchsurfing (requires auth) — skip

  4. Strava (already in location_intel.py)

  5. Komoot (keyless!):
     GET https://www.komoot.com/user/{id}
     Requires numeric ID

  6. AllTrails (already in location_intel.py)

  7. Wikiloc (keyless!):
     GET https://www.wikiloc.com/{handle}
     og:title: "{Full Name} | Wikiloc"

  8. Foursquare (requires auth mostly)

  9. Nomad List (keyless!):
     GET https://nomads.com/@{handle}.json
     Returns: JSON with real name, home city, current city, visited countries!
     This is GOLD for digital nomads!

  10. 500px (keyless!):
       GET https://500px.com/p/{handle}
       og:title: "{Full Name} | 500px"
       API (keyless!):
       GET https://api.500px.com/v1/users/show?username={handle}
       Returns: id, username, fullname, country, city, bio, followers_count!

  11. Flickr (keyless!):
       GET https://www.flickr.com/photos/{handle}
       og:title: "{Full Name}'s stream | Flickr"
       API (requires auth) but og: is good

  12. Instagram map/location (requires auth)

  13. Google Maps local guide (requires auth)

STRATEGY: Nomad List JSON (city + countries!), 500px API (name + location!), Flickr og:, Wikiloc
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def travel_intel(client: Client, seed: str) -> ModuleResult:
    """Travel intel: Nomad List JSON (city + countries!), 500px (name + location!), Flickr."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="travel_intel: no handle")

    findings: list[Finding] = []

    # 1. Nomad List JSON (keyless! — city, countries, name!)
    try:
        nm_data = await client.get_json(
            "https://nomads.com/@" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(nm_data, dict) and nm_data.get("username"):
            name = nm_data.get("name") or ""
            username = nm_data.get("username") or ""
            current_city = nm_data.get("whereabouts_current") or nm_data.get("current_city") or ""
            home_city = nm_data.get("hometown") or nm_data.get("home_city") or ""
            countries = nm_data.get("countries_visited") or nm_data.get("countries") or []
            trips = nm_data.get("trips") or []

            if name or current_city:
                findings.append(Finding(
                    kind="identity", source="travel_intel",
                    title="Nomad List: " + (name or username)
                          + (" — currently in " + current_city if current_city else ""),
                    url="https://nomads.com/@" + handle,
                    snippet="Nomad List: name=" + (name or username)
                            + (" current=" + current_city if current_city else "")
                            + (" home=" + home_city if home_city else "")
                            + (" countries=" + str(len(countries)) if countries else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity",
                          "value": "nomad_name=" + (name or username)
                                   + (" current_city=" + current_city if current_city else "")
                                   + (" home=" + home_city if home_city else "")},
                ))

                if name and len(name.split()) >= 2:
                    findings.append(Finding(
                        kind="identity", source="travel_intel",
                        title="Nomad List real name: " + name,
                        url="https://nomads.com/@" + handle,
                        snippet="NomadList: name=" + name,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "value": "real_name=" + name},
                        emit_lead={"kind": "name", "value": name},
                    ))
    except Exception:
        pass

    # 2. 500px API (keyless! — name + city + country!)
    try:
        px_data = await client.get_json(
            "https://api.500px.com/v1/users/show?username=" + handle + "&consumer_key=",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        # Try without key first
        if isinstance(px_data, dict):
            user = px_data.get("user") or {}
            if isinstance(user, dict) and user.get("username"):
                fullname = user.get("fullname") or ""
                city = user.get("city") or ""
                country = user.get("country") or ""
                bio = user.get("about") or ""

                if fullname:
                    location_parts = [p for p in [city, country] if p]
                    location = ", ".join(location_parts)

                    findings.append(Finding(
                        kind="identity", source="travel_intel",
                        title="500px: " + fullname + (" [" + location + "]" if location else ""),
                        url="https://500px.com/p/" + handle,
                        snippet="500px: name=" + fullname
                                + (" location=" + location if location else "")
                                + (" bio=" + bio[:40] if bio else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "500px",
                              "value": handle,
                              "real_name": fullname,
                              "location": location},
                    ))
    except Exception:
        pass

    # 3. Flickr og: tags
    try:
        flickr_resp = await client.get(
            "https://www.flickr.com/photos/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if flickr_resp.status_code == 200:
            html = flickr_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            if og_title and "Flickr" in og_title:
                # Format: "{Full Name}'s stream | Flickr"
                flickr_name = og_title.replace("'s stream", "").replace("'s photostream", "").replace("| Flickr", "").strip()
                if flickr_name and flickr_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="travel_intel",
                        title="Flickr: " + flickr_name,
                        url="https://www.flickr.com/photos/" + handle,
                        snippet="Flickr og:title=" + flickr_name,
                        evidence="page_check", tier=2,
                        data={"class": "identity", "platform": "flickr",
                              "value": handle},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="travel_intel: no travel/location data for @" + handle)
    return ModuleResult(findings=findings)
