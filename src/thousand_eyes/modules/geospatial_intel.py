"""Geospatial intelligence — location-based data extraction from public sources.

When we have a location clue (city, address, region), we can find more data.

Sources:
  1. IP geolocation (already in ip_geolocation.py):
     Already covered

  2. OpenStreetMap/Nominatim (keyless!):
     GET https://nominatim.openstreetmap.org/search?format=json&q={location}&limit=1
     Returns: lat, lon, display_name, address (city, country, etc.)

  3. What3Words API (requires key):
     SKIP

  4. Google Maps (requires key):
     SKIP for geolocation

  5. Phone area code → geographic location (already in phone_deep2.py):
     Already covered

  6. MapQuest (requires key): SKIP

  7. Geonames (keyless!):
     GET http://api.geonames.org/searchJSON?q={location}&maxRows=1&username=demo
     Requires free registration for real API key

  8. Country/language inference from handles:
     - Handle with accented chars → specific language region
     - Cyrillic chars → Russian/Eastern European
     - Arabic chars → MENA

  9. Timezone inference:
     - From posting patterns (times of activity)
     - From phone prefix

  10. GitHub location field (keyless!):
       GET https://api.github.com/users/{handle}
       Returns: location! (already in github_user.py)

  11. Twitter location field (keyless!):
       Profile location tag (already extracted in twitter_deep2.py)

  12. Online Maps Profile:
       Wikiloc, Komoot, AllTrails — already in location_intel.py

STRATEGY: For this arm, focus on DOMAIN/IP seed → geo enrichment:
  - MaxMind GeoIP (free tier — country level)
  - ipstack (keyless!):
    GET https://ipstack.com/ipstack_res/homepage/json_res.json?ip={ip}
    Returns: country, region, city, latitude, longitude
  - Abstract API geolocation (keyless!):
    GET https://ipgeolocation.abstractapi.com/v1/?api_key=...

  Actually best: ipapi.co already in ip_intel_deep2.py

  Let's focus on something NEW: map search for person.
  When we have a name + city combo, we can search:
  - Google Maps reviews (name on review)
  - Yelp reviews by name
  - OpenStreetMap contributions by name:
    GET https://www.openstreetmap.org/user/{handle}/history
    GET https://api.openstreetmap.org/api/0.6/user/{id}
    GET https://www.openstreetmap.org/api/0.6/changeset?user={handle}&limit=5
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def geospatial_intel(client: Client, seed: str) -> ModuleResult:
    """Geospatial intel: OpenStreetMap contributor (name + activity!), Nominatim geocoding."""
    seed_clean = seed.strip().lstrip("@")
    if not seed_clean:
        return ModuleResult(skipped="geospatial_intel: no seed")

    findings: list[Finding] = []

    # Determine seed type
    is_ip = bool(re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', seed_clean))

    # 1. OpenStreetMap contributor profile (keyless! — name + edit history!)
    if not is_ip:
        try:
            osm_resp = await client.get(
                "https://www.openstreetmap.org/user/" + seed_clean,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if osm_resp.status_code == 200:
                html = osm_resp.text
                # OSM profile has display name and description
                display_m = re.search(r'<h1[^>]*>\s*([^<]+)\s*</h1>', html, re.IGNORECASE)
                desc_m = re.search(r'<div[^>]+id="user_description"[^>]*>(.*?)</div>', html, re.IGNORECASE | re.DOTALL)
                edits_m = re.search(r'(\d[\d,]+)\s*(?:changes|edits|contributions)', html, re.IGNORECASE)

                osm_name = display_m.group(1).strip() if display_m else ""
                osm_desc = re.sub(r'<[^>]+>', '', desc_m.group(1)).strip()[:60] if desc_m else ""
                edits = edits_m.group(1) if edits_m else ""

                if osm_name and osm_name.lower() != seed_clean.lower():
                    findings.append(Finding(
                        kind="identity", source="geospatial_intel",
                        title="OpenStreetMap: @" + seed_clean + " → " + osm_name
                              + (" (" + edits + " edits)" if edits else ""),
                        url="https://www.openstreetmap.org/user/" + seed_clean,
                        snippet="OSM: handle=" + seed_clean
                                + (" name=" + osm_name if osm_name else "")
                                + (" edits=" + edits if edits else "")
                                + (" desc=" + osm_desc if osm_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "openstreetmap",
                              "value": seed_clean,
                              "real_name": osm_name},
                    ))
        except Exception:
            pass

    # 2. ipapi.co for IP seeds (additional fields: timezone, ISP, org, usage type!)
    if is_ip:
        try:
            ipapi_data = await client.get_json(
                "https://ipapi.co/" + seed_clean + "/json/",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(ipapi_data, dict) and ipapi_data.get("city"):
                city = ipapi_data.get("city") or ""
                region = ipapi_data.get("region") or ""
                country = ipapi_data.get("country_name") or ""
                org = ipapi_data.get("org") or ""
                timezone = ipapi_data.get("timezone") or ""
                lat = ipapi_data.get("latitude") or ""
                lon = ipapi_data.get("longitude") or ""

                findings.append(Finding(
                    kind="signal", source="geospatial_intel",
                    title="IP Location: " + seed_clean + " → "
                          + ", ".join(filter(None, [city, region, country])),
                    url="https://ipapi.co/" + seed_clean + "/",
                    snippet="ipapi: ip=" + seed_clean
                            + " city=" + city
                            + (" region=" + region if region else "")
                            + (" country=" + country if country else "")
                            + (" org=" + org[:30] if org else "")
                            + (" tz=" + timezone if timezone else "")
                            + (" lat=" + str(lat) + " lon=" + str(lon) if lat else ""),
                    evidence="api_check", tier=1,
                    data={"class": "news", "value": "ip_location=" + city + "," + country,
                          "city": city, "country": country, "timezone": timezone},
                ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="geospatial_intel: no geo data for: " + seed_clean)
    return ModuleResult(findings=findings)
