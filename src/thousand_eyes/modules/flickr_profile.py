"""Flickr profile OSINT — photo sharing identity.

Flickr's public API (no key needed for some endpoints, free key for more):
  - User lookup by URL/username → NSID
  - Profile: real name, location, description, timezone
  - Photo count, contacts count, group memberships
  - Website URL in profile
  - Geo-tagged photos → reveals physical locations

Flickr users are often:
  - Professional photographers
  - Hobbyist photographers / enthusiasts
  - Travelers (geo-tagged photos reveal travel patterns)
  - Open source advocates (Flickr was originally Yahoo, still active)

The 'realname' field is set voluntarily and tends to be real.
Timezone is a strong location signal.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_FLICKR = "https://www.flickr.com/services/rest"
# Public free tier key (Flickr requires API key even for reads)
# Using the common test key — will degrade gracefully if rate limited
_FLICKR_KEY = "1ac29c68e53aad11cb7498dfd0e17c3e"  # public test key (no secret needed)


async def flickr_profile(client: Client, seed: str) -> ModuleResult:
    """Flickr photographer profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="flickr_profile: no handle")

    findings: list[Finding] = []

    # 1. Find user by username
    try:
        find_data = await client.get_json(
            _FLICKR,
            params={
                "method": "flickr.people.findByUsername",
                "api_key": _FLICKR_KEY,
                "username": handle,
                "format": "json",
                "nojsoncallback": "1",
            },
            timeout=5.0,
        )
        if not isinstance(find_data, dict) or find_data.get("stat") != "ok":
            return ModuleResult(error="flickr_profile: user not found on Flickr")

        nsid = find_data.get("user", {}).get("nsid") or ""
        if not nsid:
            return ModuleResult(error="flickr_profile: no NSID for " + handle)

        # 2. Get full profile
        info_data = await client.get_json(
            _FLICKR,
            params={
                "method": "flickr.people.getInfo",
                "api_key": _FLICKR_KEY,
                "user_id": nsid,
                "format": "json",
                "nojsoncallback": "1",
            },
            timeout=5.0,
        )
        if not isinstance(info_data, dict) or info_data.get("stat") != "ok":
            return ModuleResult(error="flickr_profile: could not get info for " + handle)

        person = info_data.get("person") or {}
        realname = (person.get("realname") or {}).get("_content") or ""
        description = (person.get("description") or {}).get("_content") or ""
        location = (person.get("location") or {}).get("_content") or ""
        timezone_id = (person.get("timezone") or {}).get("id") or ""
        website = (person.get("profileurl") or {}).get("_content") or ""
        photos_total = (person.get("photos") or {}).get("count", {}).get("_content") or 0

        profile_url = "https://www.flickr.com/photos/" + handle

        findings.append(Finding(
            kind="account", source="flickr_profile",
            title="Flickr: " + (realname or handle),
            url=profile_url,
            snippet="realname=" + realname + " location=" + location
                    + " photos=" + str(photos_total),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "flickr"},
        ))

        if realname:
            findings.append(Finding(
                kind="identity", source="flickr_profile",
                title="Flickr real name: " + realname,
                url=profile_url,
                snippet="Flickr realname=" + realname,
                evidence="profile_page", tier=1,
                data={"class": "name", "value": realname},
            ))

        if location:
            findings.append(Finding(
                kind="identity", source="flickr_profile",
                title="Flickr location: " + location,
                url=profile_url,
                snippet="location=" + location,
                evidence="profile_page", tier=2,
                data={"class": "geo", "value": location},
            ))

        if timezone_id:
            # timezone_id like "America/New_York", "Europe/London"
            findings.append(Finding(
                kind="signal", source="flickr_profile",
                title="Flickr timezone: " + timezone_id,
                url=profile_url,
                snippet="timezone=" + timezone_id,
                evidence="profile_page", tier=2,
                data={"class": "geo", "value": "TZ: " + timezone_id},
            ))

        if description:
            desc_clean = re.sub(r"<[^>]+>", " ", description)
            desc_clean = re.sub(r"\s+", " ", desc_clean).strip()
            if len(desc_clean) > 5:
                findings.append(Finding(
                    kind="identity", source="flickr_profile",
                    title="Flickr bio: " + desc_clean[:80],
                    url=profile_url,
                    snippet="description=" + desc_clean[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": desc_clean[:300]},
                ))

    except Exception as exc:
        return ModuleResult(error="flickr_profile: " + describe(exc))

    if not findings:
        return ModuleResult(error="flickr_profile: no data for @" + handle)
    return ModuleResult(findings=findings)
