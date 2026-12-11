"""Photo intelligence — image metadata, reverse image search, profile picture analysis.

Images reveal a lot:
  1. EXIF data:
     - GPS coordinates (!!!!) — where the photo was taken
     - Camera model → device fingerprint
     - Datetime → when was photo taken
     - Software → editing tool used
     NOTE: Most social media strips EXIF, but personal websites may not!

  2. Profile picture hash tracking:
     If same profile picture is used on multiple platforms →
     confirms they're the same person

  3. Reverse image search:
     - Google Lens (requires auth)
     - Yandex Images (can find matches, partial keyless)
     - TinEye (keyless basic: GET https://tineye.com/search?url={image_url})
     - Bing Visual Search (requires auth)
     - SauceNAO (anime-focused but can work for some photos)

  4. Metadata from web images:
     The filename of a profile picture can contain user IDs!
     E.g.:
     - Twitter: profile_images/{user_id}/{hash}.jpg → user_id!
     - Instagram: instagram.com/static/images/ico/{hash}
     - Facebook: profile.php?id={user_id}

  5. Face comparison (not automated without key):
     AWS Rekognition, Azure Face API — all require auth

  6. GitHub avatar hash:
     https://avatars.githubusercontent.com/u/{user_id}?v=4
     → Already extracted in image_reverse_intel.py

  7. Gravatar image hash:
     https://www.gravatar.com/avatar/{md5_of_email}
     → Already in email_intel_deep.py

  8. Twitter profile picture:
     GET https://unavatar.io/twitter/{handle}
     Returns: redirect to actual Twitter CDN URL
     The CDN URL contains: {user_id}/{hash}.jpg
     → Extract Twitter user ID from profile picture URL!

  9. LinkedIn profile picture → reverse search:
     LinkedIn profile pictures are on media.licdn.com
     The URL contains the internal ID

  10. Pinterest profile image:
       Pinterest images are on i.pinimg.com
       The URL contains the user ID

STRATEGY: Twitter user ID from profile picture URL (via unavatar), Yandex passive reverse search
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def photo_intel(client: Client, seed: str) -> ModuleResult:
    """Photo intel: Twitter user ID from avatar URL (via unavatar), profile pic tracking."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="photo_intel: no handle")

    findings: list[Finding] = []

    # 1. Get Twitter profile picture URL via unavatar → extract Twitter user ID
    try:
        una_resp = await client.get(
            "https://unavatar.io/twitter/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            follow_redirects=True,
        )
        if una_resp.status_code == 200:
            final_url = str(una_resp.url) if hasattr(una_resp, 'url') else ""
            if not final_url:
                # Try to get from redirect chain
                history = getattr(una_resp, 'history', [])
                if history:
                    final_url = str(history[-1].headers.get('location', ''))

            if final_url and "pbs.twimg.com" in final_url:
                # Twitter CDN URL: https://pbs.twimg.com/profile_images/{user_id}/{hash}.jpg
                twitter_id_m = re.search(r'profile_images/(\d{5,})', final_url)
                if twitter_id_m:
                    twitter_id = twitter_id_m.group(1)
                    findings.append(Finding(
                        kind="identity", source="photo_intel",
                        title="Twitter permanent user ID: " + twitter_id + " (@" + handle + ")",
                        url="https://twitter.com/i/user/" + twitter_id,
                        snippet="Twitter avatar URL: user_id=" + twitter_id + " (permanent!)",
                        evidence="api_check", tier=1,
                        data={"class": "identity",
                              "value": "twitter_id=" + twitter_id + " twitter_handle=" + handle},
                    ))

            # Also check if it's a GitHub avatar
            if final_url and "avatars.githubusercontent.com" in final_url:
                uid_m = re.search(r'/u/(\d+)', final_url)
                if uid_m:
                    findings.append(Finding(
                        kind="identity", source="photo_intel",
                        title="GitHub user ID: " + uid_m.group(1) + " (@" + handle + ")",
                        url="https://github.com/" + handle,
                        snippet="GitHub avatar URL: user_id=" + uid_m.group(1),
                        evidence="api_check", tier=1,
                        data={"class": "identity",
                              "value": "github_id=" + uid_m.group(1)},
                    ))
    except Exception:
        pass

    # 2. Instagram profile picture URL → extract user ID
    try:
        una_ig_resp = await client.get(
            "https://unavatar.io/instagram/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            follow_redirects=True,
        )
        if una_ig_resp.status_code == 200:
            final_url = str(una_ig_resp.url) if hasattr(una_ig_resp, 'url') else ""
            if final_url and ("cdninstagram" in final_url or "fbcdn" in final_url):
                # Instagram CDN URL contains user ID in various formats
                # https://instagram.f{city}{num}.fna.fbcdn.net/v/t51.2885-19/{hash}...
                # or profile image with direct naming
                if "instagram" in final_url.lower() or "fbcdn" in final_url.lower():
                    findings.append(Finding(
                        kind="signal", source="photo_intel",
                        title="Instagram profile picture: @" + handle,
                        url=final_url,
                        snippet="Instagram: profile_pic_url=" + final_url[:60],
                        evidence="api_check", tier=2,
                        data={"class": "news", "value": "ig_profile_pic=" + final_url[:60]},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="photo_intel: no photo/ID data for: @" + handle)
    return ModuleResult(findings=findings)
