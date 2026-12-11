"""Image reverse intelligence — reverse image search, face recognition endpoints.

Profile picture OSINT:

  1. GitHub avatar (keyless!):
     GET https://api.github.com/users/{handle}
     Returns: avatar_url → actual image URL with user ID!
     GitHub avatar URL format: https://avatars.githubusercontent.com/u/{user_id}?v=4
     The user_id is PERMANENT (stays even after username changes!)

  2. Unavatar (profile picture aggregator, keyless!):
     GET https://unavatar.io/{handle}
     GET https://unavatar.io/twitter/{handle}
     GET https://unavatar.io/github/{handle}
     Returns: 302 → actual profile picture URL
     The redirect URL contains platform-specific metadata!

  3. Gravatar avatar:
     GET https://www.gravatar.com/avatar/{md5}?d=404
     200 = has avatar → confirms email is registered

  4. Clearbit Logo API:
     GET https://logo.clearbit.com/{domain}
     Returns: company logo
     Useful for verifying company domains

  5. Pimeyes (face recognition — requires subscription, skip)

  6. TinEye (reverse image search — requires API key)

  7. Google Vision API (requires auth — skip)

  8. FaceCheck.ID (keyless facial recognition via web):
     GET https://facecheck.id/search
     (Requires photo upload — not suitable for passive OSINT)

  9. Yandex Images (reverse search, works without auth):
     POST https://yandex.com/images/search?url={image_url}&rpt=imageview
     Can find other sites where the same photo appears!

  10. SocialCatfish:
      Reverse image search specifically for profile photos
      Requires subscription

  11. GitHub user ID extraction:
      From avatar URL we can get:
      https://github.com/users/{id}/avatar → reveals user ID
      User ID lets us:
      - Find old usernames (if they changed it)
      - Confirm account identity even after rename
      - Find in breach data by ID

  12. Twitter profile picture URL:
      Contains user ID in the filename!
      Format: profile_images/{user_id}/{hash}.jpg

STRATEGY: GitHub avatar URL extraction (user_id), Unavatar multi-platform,
          Gravatar hash confirmation
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def image_reverse_intel(client: Client, seed: str) -> ModuleResult:
    """Image reverse intel: GitHub user_id from avatar, Unavatar multi-platform."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="image_reverse_intel: no handle")

    findings: list[Finding] = []

    # 1. GitHub avatar URL → extract user_id (permanent!)
    try:
        gh_data = await client.get_json(
            "https://api.github.com/users/" + handle,
            headers={"Accept": "application/vnd.github.v3+json"},
        )
        if isinstance(gh_data, dict) and gh_data.get("avatar_url"):
            avatar_url = gh_data["avatar_url"]
            # Extract user_id from: https://avatars.githubusercontent.com/u/{user_id}?v=4
            uid_m = re.search(r'/u/(\d+)', avatar_url)
            gh_id = uid_m.group(1) if uid_m else ""

            if gh_id:
                findings.append(Finding(
                    kind="signal", source="image_reverse_intel",
                    title="GitHub permanent user ID: #" + gh_id + " (@" + handle + ")",
                    url="https://github.com/" + handle,
                    snippet="GitHub: user_id=" + gh_id + " (permanent, survives username changes)",
                    evidence="api_check", tier=1,
                    data={"class": "identity",
                          "value": "github_id=" + gh_id + " github_handle=" + handle},
                ))
                findings.append(Finding(
                    kind="signal", source="image_reverse_intel",
                    title="GitHub avatar: " + avatar_url[:60],
                    url=avatar_url,
                    snippet="GitHub: avatar_url=" + avatar_url,
                    evidence="api_check", tier=2,
                    data={"class": "news", "value": "avatar_url=" + avatar_url},
                ))
    except Exception:
        pass

    # 2. Unavatar.io — tries multiple platforms for profile picture
    platforms_to_try = [
        ("github", "https://unavatar.io/github/" + handle),
        ("twitter", "https://unavatar.io/twitter/" + handle),
    ]

    for platform, unavatar_url in platforms_to_try[:1]:  # Only check 1 to stay fast
        try:
            unaResp = await client.get(
                unavatar_url,
                headers={"User-Agent": "Mozilla/5.0"},
                follow_redirects=False,
            )
            if unaResp.status_code in (200, 301, 302, 307):
                # Check redirect target
                redirect_url = unaResp.headers.get("location") or ""
                if not redirect_url and unaResp.status_code == 200:
                    # Got the image directly
                    redirect_url = unavatar_url

                if redirect_url and "undefined" not in redirect_url and "default" not in redirect_url:
                    findings.append(Finding(
                        kind="signal", source="image_reverse_intel",
                        title="Profile picture: " + platform + " → " + redirect_url[:50],
                        url=redirect_url,
                        snippet="Unavatar: " + platform + " avatar_url=" + redirect_url[:60],
                        evidence="api_check", tier=2,
                        data={"class": "news", "value": "profile_pic=" + redirect_url[:80]},
                    ))
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="image_reverse_intel: no image data for: @" + handle)
    return ModuleResult(findings=findings)
