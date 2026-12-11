"""Pinterest profile intelligence — boards, real name, location, website.

Pinterest profiles are public by default and contain:
  1. Direct profile scrape:
     https://www.pinterest.com/{handle}/
     og:title: "Name (handle) | Pinterest"
     og:description: "Number of followers · Number of following · Number of pins"
     JSON data embedded: full_name, board_count, pin_count, follower_count
     username, website_url (linked and verified!)

  2. Pinterest oEmbed (keyless):
     Doesn't return profile data sadly

  3. Pinterest board data (public):
     GET https://www.pinterest.com/{handle}/_saved/
     All boards are public if profile is public
     Board names reveal interests (and sometimes location!)
     E.g., "My Home in Portland" → location

  4. Pinterest URL structure for OSINT:
     - Invite links: https://in.pinterest.com/{handle}/?invite_code=...&sender={id}
       The sender ID is a numeric Pinterest user ID!
       GET https://www.pinterest.com/resource/UserResource/get/?data={"options":{"username":"{handle}"}}
       Returns full profile including: id, full_name, website_url, location, gender

  5. Pinterest API (requires app login):
     GET https://api.pinterest.com/v5/user_account
     Skip — needs OAuth

  6. Pinterest Analytics (public):
     Not available without login

  7. Invite code sender ID extraction:
     If the URL contains &sender={id}, that's the numeric Pinterest user ID
     GET https://www.pinterest.com/resource/UserResource/get/?data={"options":{"id":"{id}"}}

For self-audit: This arm extracts full_name, location, website_url from
Pinterest's embedded JSON data — the same data the web app renders from.
"""
from __future__ import annotations

import json
import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def pinterest_intel(client: Client, seed: str) -> ModuleResult:
    """Pinterest profile: full name, location, website, board analysis."""
    # Handle both plain username and full Pinterest URLs
    seed = seed.strip()

    # Extract username from URL
    url_m = re.search(r'pinterest\.[a-z.]+/([^/?#]{2,80})/?', seed)
    if url_m:
        handle = url_m.group(1).strip("/")
    elif seed.startswith("http"):
        return ModuleResult(skipped="pinterest_intel: could not parse Pinterest URL: " + seed[:60])
    else:
        handle = seed.lstrip("@")

    if not handle or handle in ("pin", "search", "category"):
        return ModuleResult(skipped="pinterest_intel: invalid handle: " + handle)

    findings: list[Finding] = []

    # 1. Direct profile page scrape
    try:
        pi_resp = await client.get(
            "https://www.pinterest.com/" + handle + "/",
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=6.0,
            follow_redirects=True,
        )
        if pi_resp.status_code == 200:
            html = pi_resp.text
            # OG tags
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)

            # Pinterest embeds full profile data as JSON in script tags
            # Look for "full_name", "location", "website_url" in embedded JSON
            profile_json_m = re.search(
                r'"full_name"\s*:\s*"([^"]{2,80})"', html)
            location_m = re.search(r'"location"\s*:\s*"([^"]{2,60})"', html)
            website_m = re.search(r'"website_url"\s*:\s*"([^"]{5,100})"', html)
            followers_m = re.search(r'"follower_count"\s*:\s*(\d+)', html)
            following_m = re.search(r'"following_count"\s*:\s*(\d+)', html)
            pins_m = re.search(r'"pin_count"\s*:\s*(\d+)', html)
            boards_m = re.search(r'"board_count"\s*:\s*(\d+)', html)

            pi_name = (profile_json_m.group(1).strip() if profile_json_m else "")
            pi_location = (location_m.group(1).strip() if location_m else "")
            pi_website = (website_m.group(1) if website_m else "")
            followers = str(followers_m.group(1)) if followers_m else ""
            following = str(following_m.group(1)) if following_m else ""
            pins = str(pins_m.group(1)) if pins_m else ""

            # Also try OG title: "Name (handle) | Pinterest"
            if not pi_name and og_title_m:
                raw = og_title_m.group(1)
                name_m = re.match(r'^(.+?)\s*\(', raw)
                if name_m:
                    pi_name = name_m.group(1).strip()

            if pi_name and pi_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="pinterest_intel",
                    title="Pinterest: " + pi_name
                          + (" | " + pi_location if pi_location else "")
                          + (" | " + followers + " followers" if followers else ""),
                    url="https://www.pinterest.com/" + handle + "/",
                    snippet="Pinterest: name=" + pi_name + " location=" + pi_location
                            + " followers=" + followers + " pins=" + pins,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "pinterest"},
                ))
                findings.append(Finding(
                    kind="identity", source="pinterest_intel",
                    title="Pinterest real name: " + pi_name,
                    url="https://www.pinterest.com/" + handle + "/",
                    snippet="Pinterest full_name=" + pi_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": pi_name},
                ))
                if pi_location:
                    findings.append(Finding(
                        kind="identity", source="pinterest_intel",
                        title="Pinterest location: " + pi_location,
                        url="https://www.pinterest.com/" + handle + "/",
                        snippet="Pinterest location=" + pi_location,
                        evidence="profile_page", tier=1,
                        data={"class": "geo", "value": pi_location},
                    ))
                if pi_website:
                    findings.append(Finding(
                        kind="signal", source="pinterest_intel",
                        title="Pinterest website: " + pi_website[:60],
                        url=pi_website,
                        snippet="Pinterest verified website_url=" + pi_website,
                        evidence="profile_page", tier=1,
                        data={"class": "webmention", "value": pi_website},
                    ))

            # Board analysis for location/interest signals
            board_titles = re.findall(r'"name"\s*:\s*"([^"]{3,80})"', html)
            # Filter to likely board names (not generic UI strings)
            board_titles = [t for t in board_titles if
                            len(t) > 3 and not t.startswith("{") and "/" not in t][:8]
            if board_titles and pins:
                findings.append(Finding(
                    kind="signal", source="pinterest_intel",
                    title="Pinterest boards preview: " + " | ".join(board_titles[:3]),
                    url="https://www.pinterest.com/" + handle + "/",
                    snippet="Pinterest boards=" + str(board_titles[:5]) + " pins=" + pins,
                    evidence="profile_page", tier=2,
                    data={"class": "metric",
                          "value": "pi_pins=" + pins + "&boards=" + str(len(board_titles))},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="pinterest_intel: no data for " + handle)
    return ModuleResult(findings=findings)
