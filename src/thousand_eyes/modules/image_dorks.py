"""Image-based dorking and reverse image search intelligence.

Images linked to a person reveal:
  1. Google Images profile picture cache via exact URL
  2. Bing image search with person's name → photo identification
  3. Social media avatar URLs (derived from known email hash)
  4. Instagram profile picture URL (cached in CDN, correlates across platforms)
  5. Gravatar: avatar URL from MD5 hash — same image on many sites?
  6. Social proof: same avatar image found on multiple platforms

For self-audit purposes, finding all places your profile picture appears
is crucial — it confirms which accounts are yours vs. imposters.

Sources:
  - Gravatar avatar URL (from email MD5 hash)
  - GitHub avatar URL (via GitHub API)
  - Reddit avatar (from public JSON)
  - Twitter profile picture (from public API-free endpoint)

Also dorks:
  - Google image search URL construction for reverse image ready link
  - TinEye search ready link
"""
from __future__ import annotations

import hashlib
import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def image_dorks(client: Client, seed: str) -> ModuleResult:
    """Avatar/image URL harvest and dork generation for reverse image search."""
    query = seed.strip()
    if not query:
        return ModuleResult(skipped="image_dorks: no query")

    findings: list[Finding] = []
    is_email = "@" in query

    # 1. If email: Gravatar avatar
    if is_email:
        email_hash = hashlib.md5(query.lower().encode()).hexdigest()
        gravatar_img = "https://www.gravatar.com/avatar/" + email_hash + "?d=404&s=200"

        try:
            g_resp = await client.get(gravatar_img, timeout=4.0)
            if g_resp.status_code == 200 and len(g_resp.content) > 1000:
                findings.append(Finding(
                    kind="signal", source="image_dorks",
                    title="Gravatar profile picture found",
                    url="https://www.gravatar.com/" + email_hash,
                    snippet="Gravatar avatar exists for email: " + query,
                    evidence="email_keyed", tier=1,
                    data={"class": "image_url", "value": gravatar_img,
                          "field": "avatar"},
                ))
                # TinEye reverse image ready link
                findings.append(Finding(
                    kind="signal", source="image_dorks",
                    title="Reverse image search ready (TinEye + Google)",
                    url="https://tineye.com/search?url=" + gravatar_img,
                    snippet="Reverse image search for Gravatar avatar of: " + query,
                    evidence="email_keyed", tier=2,
                    data={"class": "metric", "value": "reverse_image_ready",
                          "field": "avatar"},
                ))
        except Exception:
            pass

    # 2. GitHub avatar URL (handle seed)
    elif not is_email:
        handle = query.lstrip("@")
        try:
            gh_data = await client.get_json(
                "https://api.github.com/users/" + handle,
                headers={"User-Agent": "OSINT-audit-selfcheck/1.0"},
                timeout=4.0,
            )
            if isinstance(gh_data, dict) and gh_data.get("avatar_url"):
                avatar_url = gh_data["avatar_url"]
                findings.append(Finding(
                    kind="signal", source="image_dorks",
                    title="GitHub avatar: " + avatar_url[:60],
                    url=avatar_url,
                    snippet="GitHub profile picture URL for @" + handle,
                    evidence="profile_page", tier=2,
                    data={"class": "image_url", "value": avatar_url,
                          "field": "avatar"},
                ))
                # Google reverse image search
                findings.append(Finding(
                    kind="signal", source="image_dorks",
                    title="Google reverse image search ready",
                    url="https://lens.google.com/uploadbyurl?url=" + avatar_url,
                    snippet="Google Lens reverse image for GitHub avatar of @" + handle,
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "google_lens_ready",
                          "field": "avatar"},
                ))
        except Exception:
            pass

        # Reddit avatar
        try:
            reddit_data = await client.get_json(
                "https://www.reddit.com/user/" + handle + "/about.json",
                headers={"User-Agent": "OSINT-audit-selfcheck/1.0"},
                timeout=4.0,
            )
            if isinstance(reddit_data, dict):
                rdata = reddit_data.get("data") or {}
                icon_img = rdata.get("icon_img") or ""
                if icon_img and "www.redditstatic.com/avatars/defaults" not in icon_img:
                    findings.append(Finding(
                        kind="signal", source="image_dorks",
                        title="Reddit avatar: " + icon_img[:60],
                        url=icon_img.split("?")[0],
                        snippet="Reddit profile picture URL for u/" + handle,
                        evidence="profile_page", tier=2,
                        data={"class": "image_url", "value": icon_img,
                              "field": "avatar"},
                    ))
        except Exception:
            pass

    # 3. Name-based image dork links (for name seeds)
    if not is_email and " " in query:
        # Likely a name
        encoded_name = query.replace(" ", "+")
        findings.append(Finding(
            kind="signal", source="image_dorks",
            title="Google Images dork: " + query[:40],
            url="https://www.google.com/search?tbm=isch&q=" + encoded_name,
            snippet="Google Images search for: " + query,
            evidence="profile_page", tier=3,
            data={"class": "metric", "value": "google_images_dork",
                  "field": "avatar"},
        ))
        findings.append(Finding(
            kind="signal", source="image_dorks",
            title="PimEyes face search: " + query[:40],
            url="https://pimeyes.com/en",
            snippet="PimEyes face recognition search for: " + query,
            evidence="profile_page", tier=3,
            data={"class": "metric", "value": "pimeyes_dork",
                  "field": "avatar"},
        ))

    if not findings:
        return ModuleResult(error="image_dorks: no avatar/image data for: " + query)
    return ModuleResult(findings=findings)
