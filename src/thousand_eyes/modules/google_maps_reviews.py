"""Google Maps reviews OSINT — public reviews reveal location and identity.

Google Maps "Local Guide" profiles are fully public:
  - Real name (from Google Account)
  - Profile photo
  - Number of reviews, photos contributed
  - Recent reviews: business names, cities, dates
    → confirms home city, frequented neighborhoods, travel history
  - Level badges: Local Guide level 1-10 (each level reveals number of activities)

The Google Maps profile URL follows: maps.google.com/maps/contrib/{id}
The ID is embedded in the Maps URL when you view someone's reviews.

We can't directly look up an ID from a name, but:
1. If we have a Google account profile URL (from Gmail arm), we may have the ID
2. We can search "site:maps.google.com/maps/contrib {name}" via dork
3. We can check if the YouTube channel links back to a Maps profile

This arm is primarily activated when:
  - The Gmail OSINT arm found a Google Maps contributor URL
  - The seed contains 'maps_id=...' from a previous enrichment step
  - Direct search fallback: Google "maps.google.com/maps/contrib + name"
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client
from ..models import Finding, ModuleResult
from .search_arm import GATE, serp_rows


async def google_maps_reviews(client: Client, seed: str) -> ModuleResult:
    """Find and parse Google Maps public reviewer profile."""
    seed = seed.strip()

    # Case 1: seed contains a maps contributor ID directly
    maps_id_match = re.search(r"maps_id=(\d+)", seed)
    if maps_id_match:
        maps_id = maps_id_match.group(1)
        return await _fetch_maps_profile(client, maps_id)

    # Case 2: seed is a direct maps URL
    url_match = re.search(r"maps/contrib/(\d+)", seed)
    if url_match:
        maps_id = url_match.group(1)
        return await _fetch_maps_profile(client, maps_id)

    # Case 3: Search for the name/handle in Google Maps
    if not GATE:
        return ModuleResult(skipped="google_maps_reviews: search disabled")

    handle = seed.split("|")[0].strip().lstrip("@")
    query = '"' + handle + '" site:google.com/maps/contrib'

    try:
        rows, available = await serp_rows(client, query, timeout=8.0)
    except Exception:
        return ModuleResult(error="google_maps_reviews: search failed")

    if not available:
        return ModuleResult(error="google_maps_reviews: search backend unavailable")

    findings: list[Finding] = []
    for row in (rows or [])[:5]:
        url = row[0] if isinstance(row, (tuple, list)) and row else ""
        title = row[1] if isinstance(row, (tuple, list)) and len(row) > 1 else ""
        snippet = row[2] if isinstance(row, (tuple, list)) and len(row) > 2 else ""
        if not url or "maps/contrib" not in url:
            continue

        # Extract the contributor ID from the URL
        m = re.search(r"maps/contrib/(\d+)", url)
        if not m:
            continue
        contrib_id = m.group(1)

        findings.append(Finding(
            kind="account", source="google_maps_reviews",
            title="Google Maps Local Guide: " + (str(title)[:60] or contrib_id),
            url="https://www.google.com/maps/contrib/" + contrib_id,
            snippet=str(snippet)[:160],
            evidence="body_named", tier=2,
            data={"class": "account", "platform": "google_maps",
                  "value": "https://www.google.com/maps/contrib/" + contrib_id,
                  "field": "webmention"},
        ))

    if not findings:
        return ModuleResult(error="google_maps_reviews: no Maps profile found for " + handle)
    return ModuleResult(findings=findings)


async def _fetch_maps_profile(client: Client, maps_id: str) -> ModuleResult:
    """Fetch a known Maps contributor profile by ID."""
    profile_url = "https://www.google.com/maps/contrib/" + maps_id
    findings: list[Finding] = []
    try:
        resp = await client.get(
            profile_url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=8.0,
        )
        if resp.status_code != 200:
            return ModuleResult(error="google_maps_reviews: status " + str(resp.status_code))

        html = resp.text[:20000]

        # Extract name from JSON-LD or og:title
        name_m = re.search(r'"name":"([^"]{3,80})"', html)
        name = name_m.group(1) if name_m else ""

        # Count reviews
        review_count_m = re.search(r'(\d+)\s*review', html, re.IGNORECASE)
        review_count = review_count_m.group(1) if review_count_m else "?"

        # Look for location mentions in review snippets
        locations = re.findall(r'"([A-Z][a-z]+(?:,\s*[A-Z][a-z]+)*)"', html)[:5]

        findings.append(Finding(
            kind="account", source="google_maps_reviews",
            title="Google Maps: " + (name or "Local Guide " + maps_id),
            url=profile_url,
            snippet="contributor ID=" + maps_id + " | reviews=" + review_count,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "google_maps",
                  "constellation": ["google_maps"]},
        ))

        if name:
            findings.append(Finding(
                kind="identity", source="google_maps_reviews",
                title="Google Maps name: " + name,
                url=profile_url,
                snippet="Google account display name: " + name,
                evidence="profile_page", tier=2,
                data={"class": "name", "value": name},
            ))

        for loc in locations[:3]:
            findings.append(Finding(
                kind="signal", source="google_maps_reviews",
                title="Maps location: " + loc,
                url=profile_url,
                snippet="Location mentioned in Maps reviews: " + loc,
                evidence="profile_page", tier=3,
                data={"class": "geo", "value": loc},
            ))

    except Exception as exc:
        return ModuleResult(error="google_maps_reviews: " + str(exc)[:60])

    return ModuleResult(findings=findings)
