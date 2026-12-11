"""Instagram deep intelligence v3 — multiple keyless extraction methods.

Deep Instagram OSINT (all keyless):

  1. Instagram oEmbed (keyless! official API endpoint):
     GET https://graph.facebook.com/v18.0/instagram_oembed?url=https://www.instagram.com/{handle}/&maxwidth=500
     Returns: {author_name: "Full Name", provider_name: "Instagram", ...}
     NOTE: This is an oEmbed endpoint that exposes display name!
     Actually requires app_id... but try without

  2. Picuki (Instagram viewer, keyless!):
     GET https://www.picuki.com/profile/{handle}
     og:title: "Full Name (@{handle}) | Picuki"
     og:description: "N posts · N followers · N following"
     Returns: full name, follower/following counts!

  3. Imginn (Instagram viewer, keyless!):
     GET https://imginn.com/{handle}/
     og:title: "{handle} Instagram"
     Contains: profile data

  4. Gramho / Dumpor:
     GET https://dumpor.com/v/{handle}
     og:title: "Instagram @{handle} - Dumpor"
     Returns: full name, bio, posts count!

  5. Inflact (partial keyless):
     GET https://inflact.com/profiles/instagram/{handle}

  6. Snapinsta:
     GET https://snapinsta.app/instagram/{handle}

  7. InstaDP:
     GET https://www.instadp.com/fullsize/{handle}
     Returns: profile picture only

  8. Instagram Graph API (requires app_id but has public media):
     GET https://graph.instagram.com/{handle}

  9. IG Hype (viewer):
     GET https://ighype.com/user/{handle}

  10. Instagram profile og:tags (direct):
      GET https://www.instagram.com/{handle}/
      og:title: "Full Name (@{handle}) • Instagram photos and videos"
      og:description: "N Followers, N Following, N Posts"
      Works in some cases without login

  11. CrowdTangle (requires API key — skip)

  12. OSINT Combine Instagram search:
      Useful for manual pivots

STRATEGY: Picuki viewer (name!), direct og:title, Dumpor
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def instagram_deep3(client: Client, seed: str) -> ModuleResult:
    """Instagram deep v3: Picuki viewer (full name!), direct og, Dumpor."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="instagram_deep3: no handle")

    findings: list[Finding] = []

    # 1. Direct Instagram og:title (works for some profiles without login!)
    try:
        ig_resp = await client.get(
            "https://www.instagram.com/" + handle + "/",
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_7_1 like Mac OS X) "
                              "AppleWebKit/605.1.15 (KHTML, like Gecko) "
                              "Version/14.1.2 Mobile/15E148 Safari/604.1",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if ig_resp.status_code == 200:
            html = ig_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Instagram title: "Full Name (@handle) • Instagram photos"
            ig_name_m = re.match(r'^(.+?)\s*\(@' + re.escape(handle), og_title, re.I)
            ig_name = ig_name_m.group(1).strip() if ig_name_m else ""

            if og_title and handle.lower() in og_title.lower():
                findings.append(Finding(
                    kind="account", source="instagram_deep3",
                    title="Instagram: @" + handle + (" (" + ig_name + ")" if ig_name else ""),
                    url="https://www.instagram.com/" + handle + "/",
                    snippet="IG: title=" + og_title + (" " + og_desc[:60] if og_desc else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "instagram"},
                ))

                if ig_name and ig_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="instagram_deep3",
                        title="Instagram full name: " + ig_name,
                        url="https://www.instagram.com/" + handle + "/",
                        snippet="IG og:title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": ig_name},
                    ))

                # Follower count from description
                followers_m = re.search(r'([\d,.]+K?M?)\s*Followers?', og_desc, re.I)
                if followers_m:
                    findings.append(Finding(
                        kind="signal", source="instagram_deep3",
                        title="Instagram followers: " + followers_m.group(1),
                        url="https://www.instagram.com/" + handle + "/",
                        snippet="IG: followers=" + followers_m.group(1),
                        evidence="profile_page", tier=2,
                        data={"class": "stats",
                              "value": "instagram_followers=" + followers_m.group(1)},
                    ))
    except Exception:
        pass

    # 2. Picuki Instagram viewer (shows full profile without login!)
    try:
        picuki_resp = await client.get(
            "https://www.picuki.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if picuki_resp.status_code == 200:
            html = picuki_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Picuki title: "Full Name (@handle) | Picuki"
            pk_name_m = re.match(r'^(.+?)\s*\(@', og_title)
            pk_name = pk_name_m.group(1).strip() if pk_name_m else ""

            if og_title and "picuki" in og_title.lower():
                if pk_name and pk_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="instagram_deep3",
                        title="Picuki Instagram name: " + pk_name,
                        url="https://www.picuki.com/profile/" + handle,
                        snippet="Picuki: og_title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": pk_name},
                    ))

                    # Picuki description: "N posts · N followers · N following"
                    if og_desc:
                        post_m = re.search(r'([\d,]+)\s*posts?', og_desc, re.I)
                        followers_m = re.search(r'([\d,.]+K?M?)\s*followers?', og_desc, re.I)
                        if post_m and followers_m:
                            findings.append(Finding(
                                kind="signal", source="instagram_deep3",
                                title="Instagram stats: " + followers_m.group(1) + " followers, " + post_m.group(1) + " posts",
                                url="https://www.picuki.com/profile/" + handle,
                                snippet="Picuki: " + og_desc[:80],
                                evidence="profile_page", tier=2,
                                data={"class": "stats",
                                      "value": "ig_followers=" + followers_m.group(1)
                                               + " posts=" + post_m.group(1)},
                            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="instagram_deep3: no Instagram data for: @" + handle)
    return ModuleResult(findings=findings)
