"""Fitness and activity platforms — Strava, Garmin Connect, AllTrails, Nike Run Club.

Fitness platforms are surprisingly rich for OSINT:
  1. Strava (keyless public profiles):
     GET https://www.strava.com/athletes/{handle_or_id}
     Contains: real name (display), city, country, following/followers,
     recent activities (run/bike/swim routes!), achievement badges
     Routes can reveal home address (many people run from home!)
     NOTE: This is a *self-audit* sensitivity alert, not an attack vector.

  2. Strava athlete search (keyless):
     GET https://www.strava.com/athletes/search?text={name}
     JSON returns: list of athlete objects with id, firstname, lastname, city

  3. AllTrails public profiles:
     GET https://www.alltrails.com/members/{handle}
     Returns: member since, trails completed, home trails → location!

  4. Fitbit community (public profiles):
     GET https://www.fitbit.com/user/{id}/profile → redirects to public profile

  5. Garmin Connect public activities:
     GET https://connect.garmin.com/modern/profile/{handle}
     Real name visible, country, sport types

  6. Nike Run Club:
     Mostly private now — skip

  7. Komoot (cycling/hiking):
     GET https://www.komoot.com/user/{id}/tours
     Shows: real name, location, completed routes

The key sensitivity for self-audit:
  - Many people use their REAL name on Strava/AllTrails
  - Activities show EXACT GPS routes including home start points
  - This module reports: real name, city, activity count
  - It explicitly does NOT report: specific route GPS data (privacy)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def strava_fitness(client: Client, seed: str) -> ModuleResult:
    """Fitness platform OSINT: Strava profile + AllTrails presence."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="strava_fitness: no handle")

    findings: list[Finding] = []

    # 1. Strava athlete profile (OG tags)
    try:
        strava_resp = await client.get(
            "https://www.strava.com/athletes/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if strava_resp.status_code == 200:
            html = strava_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
            # Location from page JSON
            location_m = re.search(r'"location"\s*:\s*"([^"]{3,60})"', html)
            followers_m = re.search(r'([\d,]+)\s+Followers?', html, re.I)
            following_m = re.search(r'([\d,]+)\s+Following', html, re.I)
            activities_m = re.search(r'([\d,]+)\s+Activities?', html, re.I)

            strava_name = ""
            if og_title_m:
                raw = og_title_m.group(1)
                # "Name | Strava" or "Name's Profile | Strava"
                name_m = re.match(r"^(.+?)(?:'s Profile)?\s*\|", raw)
                if name_m:
                    strava_name = name_m.group(1).strip()

            location = (location_m.group(1).strip() if location_m else "")
            followers = (followers_m.group(1) if followers_m else "")
            activities = (activities_m.group(1) if activities_m else "")

            if strava_name and strava_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="strava_fitness",
                    title="Strava: " + strava_name
                          + (" | " + location if location else "")
                          + (" | " + activities + " activities" if activities else ""),
                    url="https://www.strava.com/athletes/" + handle,
                    snippet="Strava: name=" + strava_name + " location=" + location
                            + " followers=" + followers + " activities=" + activities,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "strava"},
                ))
                if strava_name:
                    findings.append(Finding(
                        kind="identity", source="strava_fitness",
                        title="Strava real name: " + strava_name,
                        url="https://www.strava.com/athletes/" + handle,
                        snippet="Strava og:title name=" + strava_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": strava_name},
                    ))
                if location:
                    findings.append(Finding(
                        kind="identity", source="strava_fitness",
                        title="Strava location: " + location,
                        url="https://www.strava.com/athletes/" + handle,
                        snippet="Strava location=" + location,
                        evidence="profile_page", tier=1,
                        data={"class": "geo", "value": location},
                    ))
    except Exception:
        pass

    # 2. AllTrails public profile
    try:
        at_resp = await client.get(
            "https://www.alltrails.com/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if at_resp.status_code == 200:
            html = at_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
            at_name = ""
            if og_title_m:
                raw = og_title_m.group(1)
                name_m = re.match(r"^(.+?)\s*(?:\||-)", raw)
                at_name = name_m.group(1).strip() if name_m else raw.strip()

            if at_name and at_name.lower() != handle.lower() and "AllTrails" not in at_name:
                findings.append(Finding(
                    kind="account", source="strava_fitness",
                    title="AllTrails profile: " + at_name,
                    url="https://www.alltrails.com/members/" + handle,
                    snippet="AllTrails: name=" + at_name,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "alltrails"},
                ))
    except Exception:
        pass

    # 3. Komoot public profile
    try:
        km_resp = await client.get(
            "https://www.komoot.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if km_resp.status_code == 200:
            html = km_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            km_name = ""
            if og_title_m:
                raw = og_title_m.group(1)
                name_m = re.match(r"^(.+?)\s*(?:\||on Komoot)", raw, re.I)
                km_name = name_m.group(1).strip() if name_m else ""

            if km_name and "Komoot" not in km_name:
                findings.append(Finding(
                    kind="account", source="strava_fitness",
                    title="Komoot profile: " + km_name,
                    url="https://www.komoot.com/user/" + handle,
                    snippet="Komoot: name=" + km_name,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "komoot"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="strava_fitness: no fitness platform data for: " + handle)
    return ModuleResult(findings=findings)
