"""Reverse image search and avatar fingerprinting.

Profile photos are powerful identity cross-reference signals:
  1. Gravatar avatar URL:
     md5(email) → https://www.gravatar.com/avatar/{hash}
     The same photo appears on WordPress, Disqus, GitHub, Atlassian products

  2. GitHub avatar URL:
     https://avatars.githubusercontent.com/u/{user_id}
     User ID is unique, stable, and ties to GitHub account

  3. Social media CDN patterns:
     - Cloudinary hosted: often leaks original upload date
     - Imgur: reverse lookup
     - Twimg (Twitter CDN): contains tweet/account metadata

  4. TinEye search:
     GET https://tineye.com/search/?url={image_url}
     Finds where the image appears across the web
     Keyless but rate-limited

  5. Yandex reverse image:
     POST https://yandex.com/images/search?rpt=imageview
     Finds faces, identifies people from photos (Russian platform)

  6. Google reverse image (keyless via HTML scrape):
     POST https://www.google.com/searchbyimage?image_url={url}
     Returns similar images, name guesses

  7. Pimeyes (keyless tier):
     Face recognition search — requires actual image upload

  8. BetaFace API:
     GET https://www.betaface.com/api_rest/faces
     Not useful without image upload

  9. Social media handle lookup via avatar hash:
     Many platforms serve avatars via predictable URLs
     Matching avatar URLs across platforms = same person

For this arm: given a handle, find all avatar URLs and cross-match.
Given an email, fetch Gravatar and find same avatar on other platforms.
"""
from __future__ import annotations

import hashlib
import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def image_search(client: Client, seed: str) -> ModuleResult:
    """Avatar fingerprinting and cross-platform image presence."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="image_search: no seed")

    findings: list[Finding] = []

    # For email: Gravatar avatar + profile
    if "@" in seed:
        email = seed.lower()
        email_hash = hashlib.md5(email.encode()).hexdigest()
        avatar_url = "https://www.gravatar.com/avatar/" + email_hash + "?d=404&s=200"

        try:
            grav_resp = await client.get(avatar_url, timeout=3.0, follow_redirects=False)
            if grav_resp.status_code == 200:
                findings.append(Finding(
                    kind="signal", source="image_search",
                    title="Gravatar avatar exists for email: " + email,
                    url="https://en.gravatar.com/" + email_hash,
                    snippet="Gravatar avatar URL=" + avatar_url,
                    evidence="email_keyed", tier=1,
                    data={"class": "metric", "value": "gravatar_avatar=true"},
                ))

                # Try Gravatar profile image cross-platform
                # WordPress.com avatar uses same Gravatar hash
                try:
                    wp_check = await client.get(
                        "https://en.gravatar.com/" + email_hash + ".json",
                        timeout=3.0,
                    )
                    if wp_check.status_code == 200:
                        gdata = wp_check.json()
                        entries = (gdata.get("entry") or [{}])
                        for entry in entries[:1]:
                            profiles = entry.get("profileUrl") or ""
                            preferred = entry.get("preferredUsername") or ""
                            if preferred:
                                findings.append(Finding(
                                    kind="signal", source="image_search",
                                    title="Gravatar username: " + preferred,
                                    url="https://en.gravatar.com/" + preferred,
                                    snippet="Gravatar preferredUsername=" + preferred,
                                    evidence="email_keyed", tier=1,
                                    data={"class": "account", "platform": "gravatar"},
                                ))
                except Exception:
                    pass
        except Exception:
            pass

    # For handle: GitHub avatar URL
    elif seed:
        handle = seed.lstrip("@")
        try:
            # GitHub avatar redirect — returns actual CDN URL
            gh_resp = await client.get(
                "https://github.com/" + handle + ".png",
                timeout=3.0,
                follow_redirects=True,
            )
            if gh_resp.status_code == 200:
                # The final URL contains the user ID
                final_url = str(gh_resp.url)
                # Extract user ID from CDN URL: https://avatars.githubusercontent.com/u/12345678?v=4
                uid_m = re.search(r'/u/(\d+)', final_url)
                uid = uid_m.group(1) if uid_m else ""
                findings.append(Finding(
                    kind="signal", source="image_search",
                    title="GitHub avatar: github.com/" + handle
                          + (" (ID: " + uid + ")" if uid else ""),
                    url="https://github.com/" + handle,
                    snippet="GitHub avatar CDN url=" + final_url[:80] + " uid=" + uid,
                    evidence="profile_page", tier=1,
                    data={"class": "metric", "value": "github_uid=" + uid},
                ))

                # Check if same avatar on other platforms (Gravatar uses same photos)
                # Many developers use same photo on GitHub + Gravatar
                # We can check: does https://avatars.githubusercontent.com/u/{uid}?v=4
                # appear anywhere via TinEye? This would need image upload — skip for passive

                # But we CAN check: Keybase avatar is predictable
                try:
                    kb_resp = await client.get(
                        "https://keybase.io/" + handle + "/picture",
                        timeout=3.0,
                        follow_redirects=True,
                    )
                    if kb_resp.status_code == 200 and len(kb_resp.content) > 1000:
                        findings.append(Finding(
                            kind="signal", source="image_search",
                            title="Keybase avatar: same handle " + handle + " has profile photo",
                            url="https://keybase.io/" + handle,
                            snippet="Keybase.io has profile photo for handle=" + handle,
                            evidence="profile_page", tier=2,
                            data={"class": "metric", "value": "keybase_avatar=true"},
                        ))
                except Exception:
                    pass
        except Exception:
            pass

        # Check Keybase full profile (cryptographic identity!)
        try:
            kb_data = await client.get_json(
                "https://keybase.io/" + handle + "/lookup.json",
                timeout=3.0,
            )
            if isinstance(kb_data, dict):
                them = (kb_data.get("them") or [{}])[0] if isinstance(
                    kb_data.get("them"), list) else (kb_data.get("them") or {})
                if them:
                    kb_name = (them.get("profile") or {}).get("full_name") or ""
                    kb_location = (them.get("profile") or {}).get("location") or ""
                    # Linked proofs
                    kb_proofs = (them.get("proofs_summary") or {}).get("all") or []
                    kb_platforms = {p.get("proof_type"): p.get("nametag")
                                    for p in kb_proofs if p.get("proof_type") and p.get("nametag")}

                    if kb_name:
                        findings.append(Finding(
                            kind="identity", source="image_search",
                            title="Keybase: " + kb_name
                                  + (" | " + kb_location if kb_location else ""),
                            url="https://keybase.io/" + handle,
                            snippet="Keybase: name=" + kb_name + " location=" + kb_location
                                    + " proofs=" + str(list(kb_platforms.keys())[:4]),
                            evidence="profile_page", tier=1,
                            data={"class": "identity", "platform": "keybase"},
                        ))
                    # Cryptographically proven accounts
                    for platform, username in list(kb_platforms.items())[:4]:
                        findings.append(Finding(
                            kind="account", source="image_search",
                            title="Keybase proof: " + platform + " = @" + username,
                            url="https://keybase.io/" + handle,
                            snippet="Keybase cryptographic proof: " + platform
                                    + "=" + username,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": platform},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="image_search: no avatar data for: " + seed)
    return ModuleResult(findings=findings)
