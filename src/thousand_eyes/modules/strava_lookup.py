"""Strava athlete OSINT — fitness and location signals.

Strava has public athlete profiles (if the user hasn't set them private):
  - Athlete name (usually real name — it's a fitness social network)
  - City, state, country (from workout start locations)
  - Activity count, following/follower count
  - Club memberships → employer/running club/city
  - Recent activity titles (can include locations: "Morning Run in Paris")
  - Segments → specific geographic routes they run regularly

This is EXTREMELY valuable for location intelligence:
  - Workout GPS routes reveal home address area, work area
  - Club names often include city or company ("Google NYC Running Club")
  - Activity titles sometimes mention locations explicitly

We only access PUBLIC data visible without login.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def strava_lookup(client: Client, seed: str) -> ModuleResult:
    """Strava athlete profile + location inference."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="strava_lookup: no handle")

    findings: list[Finding] = []

    # 1. Try numeric athlete ID search via HTML scrape
    # Strava athlete profiles are at strava.com/athletes/{id}
    # but handle-based URLs exist too: strava.com/athletes/{username}
    profile_url = "https://www.strava.com/athletes/" + handle

    try:
        resp = await client.get(
            profile_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept": "text/html",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if resp.status_code == 404:
            return ModuleResult(error="strava_lookup: athlete not found on Strava")
        if resp.status_code != 200:
            return ModuleResult(error="strava_lookup: HTTP " + str(resp.status_code))

        html = resp.text

        # Check for private/logged-in-only profiles
        if "log in" in html.lower()[:500] and "athlete" not in html.lower()[:200]:
            return ModuleResult(error="strava_lookup: Strava profile requires login")

        # og:title → "Name on Strava"
        title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
        # Location from profile
        location_m = re.search(r'"location"\s*:\s*"([^"]{2,80})"', html)
        # Also look for city patterns
        city_m = re.search(r'[Cc]ity["\s:]+([A-Z][a-zA-Z\s,]{2,40})', html)
        # Description
        desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
        # Athlete ID in page
        athlete_id_m = re.search(r'"athlete_id"\s*:\s*(\d+)', html)
        # Club names
        club_ms = re.findall(r'"club_name"\s*:\s*"([^"]{2,60})"', html)

        name = ""
        if title_m:
            og_title = title_m.group(1).strip()
            name_m = re.match(r"^(.+?)\s+(?:on Strava|'s Activities)", og_title)
            name = (name_m.group(1) if name_m else og_title.replace(" on Strava", "")).strip()

        if name:
            findings.append(Finding(
                kind="account", source="strava_lookup",
                title="Strava: " + name,
                url=profile_url,
                snippet="Strava athlete=" + name,
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "strava"},
            ))
            if name.lower() not in (handle.lower(), handle.lower().replace("_", " ")):
                findings.append(Finding(
                    kind="identity", source="strava_lookup",
                    title="Strava name: " + name,
                    url=profile_url,
                    snippet="Strava real name=" + name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": name},
                ))

        if location_m:
            location = location_m.group(1)
            findings.append(Finding(
                kind="identity", source="strava_lookup",
                title="Strava location: " + location,
                url=profile_url,
                snippet="Strava location=" + location,
                evidence="profile_page", tier=1,
                data={"class": "geo", "value": location},
            ))

        # Club memberships (employer/city signals)
        for club in list(set(club_ms))[:3]:
            findings.append(Finding(
                kind="signal", source="strava_lookup",
                title="Strava club: " + club,
                url=profile_url,
                snippet="Strava club membership: " + club,
                evidence="profile_page", tier=2,
                data={"class": "employer", "value": club},
            ))

        if desc_m and not name:
            findings.append(Finding(
                kind="account", source="strava_lookup",
                title="Strava: @" + handle + " exists",
                url=profile_url,
                snippet="desc=" + desc_m.group(1)[:100],
                evidence="profile_page", tier=3,
                data={"class": "account", "platform": "strava"},
            ))

    except Exception as exc:
        return ModuleResult(error="strava_lookup: " + describe(exc))

    if not findings:
        return ModuleResult(error="strava_lookup: no data for @" + handle)
    return ModuleResult(findings=findings)
