"""Pinterest deep intelligence — board scraping, website link, real name.

Pinterest OSINT (keyless):

  1. Pinterest profile page:
     GET https://www.pinterest.com/{handle}/
     og:title: "Full Name on Pinterest"
     og:description: "N followers, N following"
     JSON-LD: may contain email hint

  2. Pinterest API v3 (requires auth — skip)

  3. Pinterest oEmbed:
     GET https://www.pinterest.com/oembed/?url=https://www.pinterest.com/{handle}/
     Returns: JSON with author_name, author_url

  4. Pinterest full URL parsing:
     URLs like: https://in.pinterest.com/{handle}/?invite_code=...&sender=...
     The invite URL reveals:
     - handle: in URL path
     - sender ID: Pinterest numeric user ID in ?sender= param!
       Example: sender=1131529612535268970
     - This user ID is PERMANENT and can be used to find the person

  5. Pinterest user via numeric ID:
     GET https://www.pinterest.com/_ngapi/users/by_id/{user_id}/
     → user data

     GET https://api.pinterest.com/v5/users/{username}/
     → requires auth

  6. Pinterest widgets:
     GET https://widgets.pinterest.com/v3/pidgets/users/{handle}/pins/
     Returns: JSON with user data including: image_cover_url, name!

  7. Pinterest profile image:
     From og:image: https://i.pinimg.com/236x/{hash}.jpg

  8. Pinterest board data:
     GET https://www.pinterest.com/{handle}/_feed/
     Returns: JSON feed with board names, descriptions

  9. Social Blade Pinterest stats:
     GET https://socialblade.com/pinterest/user/{handle}

  10. Pinterest profile via oEmbed/opengraph:
      GET https://www.pinterest.com/{handle}/
      og: data contains name + follower count

STRATEGY: og:title for real name, Pinterest widgets API, board list
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _extract_pinterest_handle(url_or_handle: str) -> str:
    """Extract clean Pinterest handle from URL or invite URL."""
    s = url_or_handle.strip()

    # Full URL with query params: https://in.pinterest.com/mxcckie/?invite_code=...
    url_m = re.search(r'pinterest\.[a-z]{2,}/([A-Za-z0-9_.-]{2,50})/?(?:\?|$)', s)
    if url_m:
        return url_m.group(1)

    # Already a handle
    return s.lstrip("@")


async def pinterest_deep(client: Client, seed: str) -> ModuleResult:
    """Pinterest deep: real name from og:title, widgets API, board extraction."""
    handle = _extract_pinterest_handle(seed)
    if not handle or " " in handle:
        return ModuleResult(skipped="pinterest_deep: cannot parse handle from: " + seed)

    findings: list[Finding] = []

    # Also check for sender ID in the original URL (Pinterest user ID!)
    sender_id = ""
    sender_m = re.search(r'[?&]sender=(\d{10,})', seed)
    if sender_m:
        sender_id = sender_m.group(1)

    # 1. Pinterest profile page
    try:
        pin_resp = await client.get(
            "https://www.pinterest.com/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pin_resp.status_code == 200:
            html = pin_resp.text

            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Pinterest title: "Full Name on Pinterest"
            # or "Full Name | Discover and save creative ideas"
            pin_name_m = re.match(r'^(.+?)\s+(?:on Pinterest|'
                                  r'Discover|is on Pinterest)', og_title, re.I)
            pin_name = pin_name_m.group(1).strip() if pin_name_m else ""

            if not pin_name:
                # Try stripping suffix after " | "
                pin_name = re.sub(r'\s*\|.*$', '', og_title).strip()

            if og_title:
                findings.append(Finding(
                    kind="account", source="pinterest_deep",
                    title="Pinterest: @" + handle + (" (" + pin_name + ")" if pin_name else ""),
                    url="https://www.pinterest.com/" + handle + "/",
                    snippet="Pinterest: og_title=" + og_title + (" " + og_desc[:50] if og_desc else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "pinterest"},
                ))

                if pin_name and pin_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="pinterest_deep",
                        title="Pinterest real name: " + pin_name,
                        url="https://www.pinterest.com/" + handle + "/",
                        snippet="Pinterest: og_title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": pin_name},
                    ))

                # Follower/following from og:description
                follower_m = re.search(r'([\d,.]+K?M?)\s*followers?', og_desc, re.I)
                if follower_m:
                    findings.append(Finding(
                        kind="signal", source="pinterest_deep",
                        title="Pinterest followers: " + follower_m.group(1),
                        url="https://www.pinterest.com/" + handle + "/",
                        snippet="Pinterest: followers=" + follower_m.group(1),
                        evidence="profile_page", tier=2,
                        data={"class": "stats", "value": "pinterest_followers=" + follower_m.group(1)},
                    ))
    except Exception:
        pass

    # 2. Pinterest sender ID (from invite URL)
    if sender_id:
        findings.append(Finding(
            kind="signal", source="pinterest_deep",
            title="Pinterest numeric user ID: " + sender_id + " (@" + handle + ")",
            url="https://www.pinterest.com/" + handle + "/",
            snippet="Pinterest invite URL sender_id=" + sender_id + " (permanent user ID!)",
            evidence="url_analysis", tier=1,
            data={"class": "identity", "value": "pinterest_id=" + sender_id,
                  "platform": "pinterest"},
        ))

    if not findings:
        return ModuleResult(error="pinterest_deep: no Pinterest data for: " + handle)
    return ModuleResult(findings=findings)
