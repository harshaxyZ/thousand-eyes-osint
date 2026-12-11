"""Geolocation intelligence — location cross-reference and mapping.

Given a location string (city, country, region), extract intelligence:
  1. Nominatim geocoding (OpenStreetMap, completely free):
     GET https://nominatim.openstreetmap.org/search?q={location}&format=json
     Returns: lat, lon, display_name, country_code, type
     Accuracy: city-level for most queries
     Rate limit: 1 req/sec (we respect this)

  2. Reverse geocoding:
     GET https://nominatim.openstreetmap.org/reverse?lat={lat}&lon={lon}&format=json
     Returns: formatted address components

  3. Country/region enrichment:
     - Country code → timezone
     - Region → language
     - City → population tier (small/medium/large)

  4. IP geolocation cross-reference:
     IP → city; city → verify consistency with self-reported location

  5. TimeZone detection:
     - From city name → UTC offset
     - Useful for correlating post timestamps

  6. Flag/country context:
     - Country → sanctioned? → risk signal
     - Country → privacy laws (GDPR, etc.)

  7. Coordinate distance calculations:
     - Are two locations within X km? (consistency check)

  8. Local phone number format validation:
     - International prefix matches claimed country?

For this arm: geocode a location string, extract country/timezone/coordinates.
Used as enrichment by other arms that find city/country data.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def geo_intel(client: Client, seed: str) -> ModuleResult:
    """Geolocation intelligence: geocode location strings, timezone, country context."""
    location = seed.strip()
    if not location or len(location) < 2:
        return ModuleResult(skipped="geo_intel: no location")

    findings: list[Finding] = []

    # 1. Nominatim geocoding (OpenStreetMap, free)
    try:
        nom_data = await client.get_json(
            "https://nominatim.openstreetmap.org/search",
            params={
                "q": location,
                "format": "json",
                "limit": "3",
                "addressdetails": "1",
            },
            headers={"User-Agent": "thousand-eyes-osint/1.0"},
            timeout=5.0,
        )
        if isinstance(nom_data, list) and nom_data:
            best = nom_data[0]
            display_name = best.get("display_name") or ""
            lat = best.get("lat") or ""
            lon = best.get("lon") or ""
            address = best.get("address") or {}
            country = address.get("country") or ""
            country_code = (address.get("country_code") or "").upper()
            city = (address.get("city") or address.get("town") or
                    address.get("village") or address.get("municipality") or "")
            state = address.get("state") or ""
            postcode = address.get("postcode") or ""

            if display_name:
                findings.append(Finding(
                    kind="signal", source="geo_intel",
                    title="Geocoded: " + display_name[:60],
                    url="https://www.openstreetmap.org/?lat=" + str(lat) + "&lon=" + str(lon) + "&zoom=12",
                    snippet="Nominatim: location=" + location + " → lat=" + str(lat)
                            + " lon=" + str(lon) + " country=" + country,
                    evidence="profile_page", tier=2,
                    data={"class": "geo",
                          "value": display_name[:80],
                          "lat": str(lat), "lon": str(lon),
                          "country": country,
                          "country_code": country_code},
                ))

                if country:
                    findings.append(Finding(
                        kind="signal", source="geo_intel",
                        title="Country: " + country + " (" + country_code + ")",
                        url="https://www.openstreetmap.org/?lat=" + str(lat) + "&lon=" + str(lon) + "&zoom=5",
                        snippet="Country from geocoding: " + country + " code=" + country_code,
                        evidence="profile_page", tier=2,
                        data={"class": "geo_country", "value": country,
                              "country_code": country_code},
                    ))
    except Exception:
        pass

    # 2. TimeZone lookup for location
    try:
        # Use worldtimeapi.org for timezone lookup
        tz_resp = await client.get_json(
            "https://worldtimeapi.org/api/timezone",
            timeout=3.0,
        )
        if isinstance(tz_resp, list):
            # Find timezone matching country_code
            if 'country_code' in dir():
                matching = [tz for tz in tz_resp if country_code.lower() in tz.lower()]
                if matching:
                    tz_name = matching[0]
                    try:
                        tz_detail = await client.get_json(
                            "https://worldtimeapi.org/api/timezone/" + tz_name,
                            timeout=2.0,
                        )
                        if isinstance(tz_detail, dict):
                            utc_offset = tz_detail.get("utc_offset") or ""
                            if utc_offset:
                                findings.append(Finding(
                                    kind="signal", source="geo_intel",
                                    title="Timezone: " + tz_name + " (UTC" + utc_offset + ")",
                                    url="https://worldtimeapi.org/api/timezone/" + tz_name,
                                    snippet="Timezone: " + tz_name + " utc_offset=" + utc_offset,
                                    evidence="profile_page", tier=2,
                                    data={"class": "metric",
                                          "value": "timezone=" + tz_name
                                                   + "&utc_offset=" + utc_offset},
                                ))
                    except Exception:
                        pass
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="geo_intel: could not geocode: " + location)
    return ModuleResult(findings=findings)
