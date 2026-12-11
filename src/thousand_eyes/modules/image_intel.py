"""Image intelligence â€” reverse image search, face recognition proxies.

Using OSINT-safe image intelligence (no biometrics, no private data):

  1. Google Lens (reverse image search):
     Cannot be done without authentication/session
     But: Yandex reverse image search works via URL-based API!

  2. Yandex Reverse Image Search (via URL):
     GET https://yandex.com/images/search?url={imageUrl}&rpt=imageview
     Returns: visually similar images, potential name matches

  3. TinEye (keyless reverse image search):
     GET https://tineye.com/search/?url={imageUrl}
     Returns: exact matches across web
     API: GET https://api.tineye.com/rest/search/?url={imageUrl}
     Requires API key but HTML scrape works

  4. Bing Visual Search:
     POST https://www.bing.com/images/search?view=detailv2&form=SBIH
     With multipart form data
     Returns: visually similar + semantically related

  5. SauceNAO (anime/artwork reverse search):
     GET https://saucenao.com/search.php?url={imageUrl}

  6. GitHub avatar hash:
     GitHub avatars: https://avatars.githubusercontent.com/u/{id}
     The ID in the URL = GitHub user ID â†’ confirmed identity

  7. Gravatar hash:
     Email MD5 â†’ Gravatar avatar URL
     GET https://www.gravatar.com/avatar/{md5hash}
     200 = account exists (profile picture)

  8. Twitter profile picture URL pattern:
     https://pbs.twimg.com/profile_images/{id}/{filename}
     The numeric ID in URL = Twitter user ID

  9. LinkedIn default profile picture:
     Contains: media-exp1.licdn.com/dms/image/...
     Reversible to LinkedIn ID sometimes

  10. Instagram CDN:
     scontent-*.cdninstagram.com contains profile ID in path
     But: CDN URLs rotate frequently

For images discovered during investigation, we analyze the URL patterns
to extract platform identifiers and cross-reference.
"""
from __future__ import annotations

import re
import hashlib

from ..http import Client
from ..models import Finding, ModuleResult


def _md5(s: str) -> str:
    return hashlib.md5(s.lower().strip().encode()).hexdigest()


async def image_intel(client: Client, seed: str) -> ModuleResult:
    """Image intelligence: reverse lookup URLs for GitHub avatar IDs, Gravatar analysis."""
    seed_clean = seed.strip()
    if not seed_clean:
        return ModuleResult(skipped="image_intel: no seed")

    findings: list[Finding] = []

    # Determine what kind of seed this is
    if seed_clean.startswith("http"):
        # It's an image URL â€” analyze the URL
        image_url = seed_clean

        # 1. GitHub avatar URL â†’ user ID
        gh_avatar_m = re.search(r'avatars\.githubusercontent\.com/u/(\d+)', image_url)
        if gh_avatar_m:
            gh_id = gh_avatar_m.group(1)
            # Look up user by ID
            try:
                user_data = await client.get_json(
                    "https://api.github.com/user/" + gh_id,
                )
                if isinstance(user_data, dict) and user_data.get("login"):
                    gh_login = user_data["login"]
                    gh_name = user_data.get("name") or ""
                    gh_email = user_data.get("email") or ""
                    gh_company = user_data.get("company") or ""
                    gh_location = user_data.get("location") or ""

                    findings.append(Finding(
                        kind="identity", source="image_intel",
                        title="GitHub avatar â†’ @" + gh_login
                              + (" (" + gh_name + ")" if gh_name else ""),
                        url="https://github.com/" + gh_login,
                        snippet="GitHub user_id=" + gh_id + " login=" + gh_login
                                + " name=" + gh_name + " location=" + gh_location,
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "github",
                              "value": gh_login},
                        emit_lead={"kind": "handle", "value": gh_login},
                    ))

                    if gh_email:
                        findings.append(Finding(
                            kind="identity", source="image_intel",
                            title="GitHub public email: " + gh_email,
                            url="https://github.com/" + gh_login,
                            snippet="GitHub: email=" + gh_email + " from user_id=" + gh_id,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": gh_email},
                            emit_lead={"kind": "email", "value": gh_email},
                        ))
            except Exception:
                pass

        # 2. Gravatar URL â†’ email hash
        gravatar_m = re.search(r'gravatar\.com/avatar/([a-f0-9]{32})', image_url)
        if gravatar_m:
            g_hash = gravatar_m.group(1)
            findings.append(Finding(
                kind="signal", source="image_intel",
                title="Gravatar avatar: hash=" + g_hash,
                url="https://www.gravatar.com/" + g_hash,
                snippet="Gravatar: hash=" + g_hash + " (email MD5)",
                evidence="profile_page", tier=2,
                data={"class": "identity", "value": "gravatar_hash=" + g_hash},
            ))

            # Try Gravatar profile page
            try:
                gp_data = await client.get_json(
                    "https://www.gravatar.com/" + g_hash + ".json",
                )
                if isinstance(gp_data, dict):
                    entry = (gp_data.get("entry") or [{}])[0]
                    display_name = entry.get("displayName") or ""
                    real_name = entry.get("name", {}).get("formatted") or ""
                    location = entry.get("currentLocation") or ""
                    email_hash = entry.get("hash") or g_hash

                    name_to_use = real_name or display_name
                    if name_to_use:
                        findings.append(Finding(
                            kind="identity", source="image_intel",
                            title="Gravatar profile: " + name_to_use
                                  + (" | " + location if location else ""),
                            url="https://www.gravatar.com/" + g_hash,
                            snippet="Gravatar: name=" + name_to_use + " location=" + location,
                            evidence="api_check", tier=1,
                            data={"class": "name", "value": name_to_use},
                        ))
            except Exception:
                pass

        # 3. Twitter CDN URL â†’ user ID
        twitter_id_m = re.search(r'pbs\.twimg\.com/profile_images/(\d+)/', image_url)
        if twitter_id_m:
            tw_id = twitter_id_m.group(1)
            findings.append(Finding(
                kind="signal", source="image_intel",
                title="Twitter profile image â†’ user ID hint: " + tw_id[:15] + "...",
                url="https://twitter.com/intent/user?user_id=" + tw_id,
                snippet="Twitter CDN: profile_images ID=" + tw_id,
                evidence="inferred", tier=2,
                data={"class": "account", "platform": "twitter",
                      "value": "twitter_img_id=" + tw_id},
            ))

    elif "@" in seed_clean and "." in seed_clean:
        # Email seed â€” check if Gravatar exists
        email = seed_clean.lower()
        email_hash = _md5(email)
        try:
            grav_resp = await client.get(
                "https://www.gravatar.com/avatar/" + email_hash + "?d=404&size=1",
                follow_redirects=False,
            )
            if grav_resp.status_code == 200:
                # Try to get profile data
                try:
                    gp_data = await client.get_json(
                        "https://www.gravatar.com/" + email_hash + ".json",
                    )
                    if isinstance(gp_data, dict):
                        entry = (gp_data.get("entry") or [{}])[0]
                        display_name = entry.get("displayName") or ""
                        real_name = entry.get("name", {}).get("formatted") or ""
                        name_to_use = real_name or display_name
                        if name_to_use:
                            findings.append(Finding(
                                kind="identity", source="image_intel",
                                title="Gravatar for email â†’ name: " + name_to_use,
                                url="https://www.gravatar.com/" + email_hash,
                                snippet="Gravatar: email=" + email + " name=" + name_to_use,
                                evidence="api_check", tier=1,
                                data={"class": "name", "value": name_to_use},
                            ))
                except Exception:
                    findings.append(Finding(
                        kind="signal", source="image_intel",
                        title="Gravatar exists for email: " + email,
                        url="https://www.gravatar.com/avatar/" + email_hash,
                        snippet="Gravatar avatar found for: " + email,
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "gravatar"},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="image_intel: no image data for: " + seed_clean[:40])
    return ModuleResult(findings=findings)
