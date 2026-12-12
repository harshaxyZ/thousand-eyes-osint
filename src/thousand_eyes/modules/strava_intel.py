"""Strava fitness/running profile OSINT — real name, location, activity counts.

Strava public athlete profiles at strava.com/athletes/{handle} expose:
  - og:title: "{First Last} | Strava"
  - og:description: activity summary with location
  - Public activities can reveal home location (run/ride start points)

Strava athlete search (keyless):
  GET https://www.strava.com/athletes/search?text={handle}
  Returns JSON with firstname, lastname, city, country.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


async def strava_intel(client: Client, seed: str) -> ModuleResult:
    """Strava athlete profile: real name, location, activity stats."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="strava_intel: no handle")

    findings: list[Finding] = []
    profile_url = f"https://www.strava.com/athletes/{handle}"

    # 1. Direct athlete profile page
    try:
        resp = await client.get(
            profile_url,
            headers={"User-Agent": _UA, "Accept-Language": "en-US,en;q=0.9"},
        )
        if resp.status_code == 200:
            html = resp.text

            # og:title: "{Full Name} | Strava"
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            name = re.sub(r'\s*\|\s*Strava\s*$', '', og_title, flags=re.IGNORECASE).strip()

            # og:description for location and activity summary
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if name and "strava" not in name.lower() and len(name) > 1:
                findings.append(Finding(
                    kind="account", source="strava_intel",
                    title=f"Strava: @{handle} → {name}",
                    url=profile_url,
                    snippet=f"Strava: name={name}" + (f" | {og_desc[:80]}" if og_desc else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "strava", "value": handle, "display_name": name},
                ))

                if name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="strava_intel",
                        title=f"Strava real name: {name}",
                        url=profile_url,
                        snippet=f"Strava og:title real name: {name}",
                        evidence="page_check", tier=1,
                        data={"class": "name", "value": name},
                    ))

            # Location from og:description
            if og_desc:
                loc_m = re.search(r'(?:from|in|lives in|based in)\s+([A-Z][^,.]+(?:,\s*[A-Z][^,.]+)?)', og_desc, re.IGNORECASE)
                if loc_m:
                    location = loc_m.group(1).strip()
                    findings.append(Finding(
                        kind="identity", source="strava_intel",
                        title=f"Strava location: {location}",
                        url=profile_url,
                        snippet=f"Strava og:description location: {location}",
                        evidence="page_check", tier=2,
                        data={"class": "geo", "value": location},
                    ))
    except Exception:
        pass

    # 2. Strava athlete search (keyless JSON)
    try:
        search_resp = await client.get(
            f"https://www.strava.com/athletes/search",
            params={"text": handle},
            headers={"User-Agent": _UA, "Accept": "application/json, text/javascript, */*; q=0.01",
                     "X-Requested-With": "XMLHttpRequest"},
        )
        if search_resp.status_code == 200:
            try:
                data = search_resp.json()
                athletes = data if isinstance(data, list) else (data.get("athletes") or data.get("results") or [])
                for athlete in athletes[:3]:
                    if not isinstance(athlete, dict):
                        continue
                    fname = athlete.get("firstname") or ""
                    lname = athlete.get("lastname") or ""
                    city = athlete.get("city") or ""
                    country = athlete.get("country") or ""
                    full_name = f"{fname} {lname}".strip()
                    athlete_id = athlete.get("id") or ""
                    if full_name and len(full_name) > 2:
                        athlete_url = f"https://www.strava.com/athletes/{athlete_id}" if athlete_id else profile_url
                        findings.append(Finding(
                            kind="identity", source="strava_intel",
                            title=f"Strava search: {full_name}" + (f" ({city})" if city else ""),
                            url=athlete_url,
                            snippet=f"Strava athlete search: name={full_name} city={city} country={country}",
                            evidence="api_keyless", tier=1,
                            data={"class": "name", "value": full_name, "city": city, "country": country},
                        ))
            except Exception:
                pass
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"strava_intel: no public profile for @{handle}")
    return ModuleResult(findings=findings)
