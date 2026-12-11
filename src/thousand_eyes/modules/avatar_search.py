"""Avatar/profile picture reverse search — find the same face across platforms.

When we have a confirmed profile picture URL (from GitHub, Gravatar, Instagram,
Twitter, etc.), we can search for it on other platforms:

1. TinEye reverse image search (keyless HTML)
2. Google Images reverse search (keyless redirect)
3. Yandex Images reverse search (best for social media faces)
4. Bing Visual Search

Additionally:
- Instagram CDN URLs follow a known pattern — the user ID is embedded
- GitHub avatar URLs contain the numeric user ID
- Gravatar hash → check on multiple platforms (FB, Disqus, etc.)

This arm runs on handle seeds that have an avatar URL in their profile data.
The avatar URL is passed as "handle|avatar=<url>" by the graph machinery.
"""
from __future__ import annotations

import hashlib
import re
import urllib.parse

from ..http import Client
from ..models import Finding, ModuleResult


async def avatar_search(client: Client, seed: str) -> ModuleResult:
    """Reverse search a profile picture URL."""
    if "|avatar=" not in seed:
        return ModuleResult(skipped="avatar_search: no avatar in seed")

    handle, avatar_url = seed.split("|avatar=", 1)
    handle = handle.strip()
    avatar_url = avatar_url.strip()

    if not avatar_url or not avatar_url.startswith("http"):
        return ModuleResult(skipped="avatar_search: invalid avatar URL")

    findings: list[Finding] = []

    # 1. TinEye — just construct the search URL as a lead
    tineye_url = "https://tineye.com/search?url=" + urllib.parse.quote(avatar_url, safe="")
    findings.append(Finding(
        kind="signal", source="avatar_search",
        title="TinEye reverse image search",
        url=tineye_url,
        snippet="Reverse image search for avatar: " + avatar_url[:60],
        evidence="profile_page", tier=3,
        data={"class": "exposure", "value": tineye_url, "field": "history"},
    ))

    # 2. Google Images reverse search URL
    google_img_url = ("https://www.google.com/searchbyimage?image_url="
                      + urllib.parse.quote(avatar_url, safe=""))
    findings.append(Finding(
        kind="signal", source="avatar_search",
        title="Google Images reverse search",
        url=google_img_url,
        snippet="Google reverse image for: " + avatar_url[:60],
        evidence="profile_page", tier=3,
        data={"class": "exposure", "value": google_img_url, "field": "history"},
    ))

    # 3. Yandex reverse image search
    yandex_img_url = ("https://yandex.com/images/search?source=collections"
                      "&url=" + urllib.parse.quote(avatar_url, safe="")
                      + "&rpt=imageview")
    findings.append(Finding(
        kind="signal", source="avatar_search",
        title="Yandex Images reverse search",
        url=yandex_img_url,
        snippet="Yandex reverse image for: " + avatar_url[:60],
        evidence="profile_page", tier=3,
        data={"class": "exposure", "value": yandex_img_url, "field": "history"},
    ))

    # 4. Extract numeric user ID from GitHub avatar URLs
    # GitHub: https://avatars.githubusercontent.com/u/12345678
    gh_id_match = re.search(r"avatars\.githubusercontent\.com/u/(\d+)", avatar_url)
    if gh_id_match:
        gh_id = gh_id_match.group(1)
        # Cross-reference: GitHub user ID is permanent, can verify via API
        findings.append(Finding(
            kind="signal", source="avatar_search",
            title="GitHub numeric user ID: " + gh_id,
            url="https://api.github.com/user/" + gh_id,
            snippet="GitHub avatar URL contains numeric user ID: " + gh_id,
            evidence="profile_page", tier=2,
            data={"class": "metric", "value": "GitHub ID: " + gh_id, "field": "history"},
        ))

    # 5. Instagram CDN: the user ID is in the URL
    # https://instagram.fxxx1-1.fna.fbcdn.net/v/.../{user_id}/...
    ig_id_match = re.search(r"fbcdn\.net/v/[^/]+/[^/]+/[^/]+/(\d{10,})", avatar_url)
    if ig_id_match:
        ig_id = ig_id_match.group(1)
        findings.append(Finding(
            kind="signal", source="avatar_search",
            title="Instagram numeric user ID: " + ig_id,
            url="https://www.instagram.com/web/friendships/" + ig_id + "/follow/",
            snippet="Instagram CDN URL contains numeric user ID: " + ig_id,
            evidence="profile_page", tier=2,
            data={"class": "metric", "value": "Instagram ID: " + ig_id, "field": "history"},
        ))

    # 6. Check if the same avatar hash is used as Gravatar
    # Only meaningful if we have a plain face photo URL, not a CDN path
    if "gravatar" not in avatar_url and "githubusercontent" not in avatar_url:
        findings.append(Finding(
            kind="signal", source="avatar_search",
            title="Avatar image for cross-platform search",
            url=avatar_url,
            snippet="Profile picture source URL: " + avatar_url[:100],
            evidence="profile_page", tier=3,
            data={"class": "metric", "value": avatar_url, "field": "history"},
        ))

    return ModuleResult(findings=findings)
