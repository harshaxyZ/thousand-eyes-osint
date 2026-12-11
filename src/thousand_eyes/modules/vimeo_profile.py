"""Vimeo profile OSINT — video creator identity.

Vimeo's public API (keyless for public profiles):
  - Profile: name, bio, location, website
  - Video count, total views, followers
  - Staff picks / featured work
  - Links to other platforms (social links in bio)

Vimeo is used by:
  - Filmmakers / cinematographers
  - Designers and creative professionals
  - Journalists (documentary work)
  - Corporate video creators

The 'location' and 'bio' fields are set by real people for professional reasons
and tend to be accurate. Website often points to portfolio/agency.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_VIMEO = "https://api.vimeo.com"


async def vimeo_profile(client: Client, seed: str) -> ModuleResult:
    """Vimeo creator profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="vimeo_profile: no handle")

    findings: list[Finding] = []
    profile_url = "https://vimeo.com/" + handle

    # Vimeo public HTML profile scrape (API needs OAuth for most endpoints)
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
            return ModuleResult(error="vimeo_profile: not found on Vimeo")
        if resp.status_code != 200:
            return ModuleResult(error="vimeo_profile: HTTP " + str(resp.status_code))

        html = resp.text

        # og:title → "Name on Vimeo" or just the name
        title_m = re.search(r'<meta property="og:title" content="([^"]{2,100})"', html)
        # og:description
        desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
        # JSON config in page
        config_m = re.search(r'"user"\s*:\s*\{([^}]{20,2000})\}', html)

        name = ""
        location = ""
        bio = ""

        if title_m:
            og_title = title_m.group(1).strip()
            name_m = re.match(r"^(.+?)\s+on Vimeo", og_title)
            name = (name_m.group(1) if name_m else og_title.replace(" on Vimeo", "")).strip()

        # Try JSON data extraction
        json_ms = re.findall(r'"location"\s*:\s*"([^"]{2,80})"', html)
        if json_ms:
            location = json_ms[0]

        bio_m = re.search(r'"bio"\s*:\s*"([^"]{5,500})"', html)
        if bio_m:
            bio = bio_m.group(1).replace("\\n", "\n").replace("\\u0026", "&")

        website_m = re.search(r'"url"\s*:\s*"(https?://[^"]{5,100})"', html)
        website = website_m.group(1) if website_m else ""

        # Follower/video stats
        followers_m = re.search(r'"followers_total"\s*:\s*(\d+)', html)
        videos_m = re.search(r'"videos_total"\s*:\s*(\d+)', html)

        if name:
            findings.append(Finding(
                kind="account", source="vimeo_profile",
                title="Vimeo: " + name,
                url=profile_url,
                snippet="name=" + name + " location=" + location,
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "vimeo"},
            ))
            if name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="vimeo_profile",
                    title="Vimeo name: " + name,
                    url=profile_url,
                    snippet="Vimeo display name=" + name,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": name},
                ))

        if location:
            findings.append(Finding(
                kind="identity", source="vimeo_profile",
                title="Vimeo location: " + location,
                url=profile_url,
                snippet="location=" + location,
                evidence="profile_page", tier=2,
                data={"class": "geo", "value": location},
            ))

        if bio:
            findings.append(Finding(
                kind="identity", source="vimeo_profile",
                title="Vimeo bio: " + bio[:80],
                url=profile_url,
                snippet="bio=" + bio[:200],
                evidence="profile_page", tier=2,
                data={"class": "bio", "value": bio[:300]},
            ))

        if website and "vimeo.com" not in website:
            findings.append(Finding(
                kind="signal", source="vimeo_profile",
                title="Vimeo website: " + website[:60],
                url=website,
                snippet="website=" + website,
                evidence="profile_page", tier=2,
                data={"class": "webmention", "value": website},
            ))

        if desc_m and not name:
            # Fallback if JSON parsing failed
            findings.append(Finding(
                kind="account", source="vimeo_profile",
                title="Vimeo profile: @" + handle,
                url=profile_url,
                snippet="desc=" + desc_m.group(1)[:100],
                evidence="profile_page", tier=3,
                data={"class": "account", "platform": "vimeo"},
            ))

    except Exception as exc:
        return ModuleResult(error="vimeo_profile: " + describe(exc))

    if not findings:
        return ModuleResult(error="vimeo_profile: no data for @" + handle)
    return ModuleResult(findings=findings)
