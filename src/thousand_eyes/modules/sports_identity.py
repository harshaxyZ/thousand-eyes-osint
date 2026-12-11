"""Sports identity OSINT — athlete profiles and sports platform presence.

Sports platforms reveal real identities:
  Strava (already covered) — but also:
  Garmin Connect (public activities) — GPS/fitness data
  MapMyRun / MapMyRide — workout activity, real name
  TrainingPeaks public athletes
  Runkeeper public profiles
  AllTrails (hiking) — real name, location, completed trails
  FatMap — ski/mountaineer profiles

Also covers:
  - ESPN athlete search (professional athletes)
  - 23andMe community profiles (genetics research participants)
  - Peloton public profiles (home fitness)
  - Concept2 rowing/skiing ranking database

The key insight: fitness communities require real names for competition
records, Strava segments, race results. Location is implied by their
regular running routes.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def sports_identity(client: Client, seed: str) -> ModuleResult:
    """Fitness/sports platform OSINT: AllTrails, Concept2, Peloton."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="sports_identity: no handle")

    findings: list[Finding] = []

    # 1. Peloton public profile
    try:
        pelo_data = await client.get_json(
            "https://api.onepeloton.com/api/user/" + handle,
            headers={"Accept": "application/json"},
            timeout=5.0,
        )
        if isinstance(pelo_data, dict) and not pelo_data.get("message"):
            pelo_name = pelo_data.get("name") or ""
            pelo_username = pelo_data.get("username") or handle
            pelo_location = pelo_data.get("location") or ""
            pelo_bio = pelo_data.get("short_bio") or ""
            pelo_workouts = pelo_data.get("total_workouts") or 0
            pelo_following = pelo_data.get("following_count") or 0
            pelo_followers = pelo_data.get("followers_count") or 0
            pelo_instagram = pelo_data.get("instagram_username") or ""
            pelo_twitter = pelo_data.get("twitter_username") or ""

            findings.append(Finding(
                kind="account", source="sports_identity",
                title="Peloton: " + (pelo_name or pelo_username),
                url="https://members.onepeloton.com/members/" + pelo_username + "/overview",
                snippet="name=" + pelo_name + " workouts=" + str(pelo_workouts),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "peloton"},
            ))

            if pelo_name and pelo_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="sports_identity",
                    title="Peloton name: " + pelo_name,
                    url="https://members.onepeloton.com/members/" + pelo_username + "/overview",
                    snippet="Peloton real name=" + pelo_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": pelo_name},
                ))

            if pelo_location:
                findings.append(Finding(
                    kind="identity", source="sports_identity",
                    title="Peloton location: " + pelo_location,
                    url="https://members.onepeloton.com/members/" + pelo_username + "/overview",
                    snippet="location=" + pelo_location,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": pelo_location},
                ))

            if pelo_instagram:
                findings.append(Finding(
                    kind="signal", source="sports_identity",
                    title="Peloton → Instagram: @" + pelo_instagram,
                    url="https://www.instagram.com/" + pelo_instagram,
                    snippet="Peloton explicit Instagram: @" + pelo_instagram,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "instagram", "value": pelo_instagram},
                ))

            if pelo_twitter:
                findings.append(Finding(
                    kind="signal", source="sports_identity",
                    title="Peloton → Twitter: @" + pelo_twitter,
                    url="https://twitter.com/" + pelo_twitter,
                    snippet="Peloton explicit Twitter: @" + pelo_twitter,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "twitter", "value": pelo_twitter},
                ))
    except Exception:
        pass

    # 2. AllTrails public profile
    try:
        at_resp = await client.get(
            "https://www.alltrails.com/members/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if at_resp.status_code == 200:
            html = at_resp.text
            title_m = re.search(r'<title>([^<]{3,80})</title>', html)
            meta_m = re.search(r'<meta name="description" content="([^"]{5,200})"', html)
            loc_m = re.search(r'"location"\s*:\s*"([^"]{2,80})"', html)
            name_m = re.search(r'"name"\s*:\s*"([^"]{2,80})"', html)

            if title_m and "AllTrails" in title_m.group(1):
                at_title = title_m.group(1).replace(" | AllTrails", "").strip()
                if at_title and at_title.lower() != handle.lower():
                    findings.append(Finding(
                        kind="account", source="sports_identity",
                        title="AllTrails: " + at_title,
                        url="https://www.alltrails.com/members/" + handle,
                        snippet="AllTrails member=" + at_title,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "alltrails"},
                    ))
                    findings.append(Finding(
                        kind="identity", source="sports_identity",
                        title="AllTrails name: " + at_title,
                        url="https://www.alltrails.com/members/" + handle,
                        snippet="AllTrails real name=" + at_title,
                        evidence="profile_page", tier=2,
                        data={"class": "name", "value": at_title},
                    ))

            if loc_m:
                findings.append(Finding(
                    kind="identity", source="sports_identity",
                    title="AllTrails location: " + loc_m.group(1),
                    url="https://www.alltrails.com/members/" + handle,
                    snippet="location=" + loc_m.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": loc_m.group(1)},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="sports_identity: no data for @" + handle)
    return ModuleResult(findings=findings)
