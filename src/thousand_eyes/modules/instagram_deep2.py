"""Instagram deep intelligence v2 — story links, tagged photos, mentions.

Instagram data sources (all passive, no auth):

  1. Instagram basic profile scrape (og: tags):
     GET https://www.instagram.com/{handle}/
     og:title: "{Full Name} (@handle) - Instagram"
     og:description: "followers, following, posts"
     Extract: full name!

  2. Instagram JSON API (deprecated but sometimes still works):
     GET https://www.instagram.com/{handle}/?__a=1
     Returns: profile JSON with bio, link, counts
     Rate limited

  3. Instabio / similar bio link aggregators:
     Instagram profiles often have bio links like:
     - linktr.ee/{handle}
     - beacons.ai/{handle}
     - bio.site/{handle}
     - msha.ke/{handle}
     - stan.store/{handle}
     Following the bio link reveals more identity info!

  4. Instagram Story links (via pinned highlights):
     Highlights visible in og: image metadata sometimes

  5. Cross-platform from Instagram:
     Instagram bio often contains:
     - YouTube channel link
     - TikTok @handle
     - Twitter @handle
     - Email for business
     - Telegram username

  6. Instagram tagged locations:
     If posts are public, tagged locations reveal where person lives/works

  7. Picodash (public Instagram analytics):
     GET https://www.picodash.com/@{handle}
     Shows engagement stats

  8. Instagram hashtag search:
     Users who post with specific niche hashtags are findable

  9. Social Blade (Instagram stats):
     GET https://socialblade.com/instagram/user/{handle}
     Shows: follower count history, following, estimated earnings

  10. HypeAuditor:
      GET https://hypeauditor.com/instagram/{handle}/
      Shows: audience demographics, authenticity score, engagement

  11. IGBlade (Instagram analytics):
      GET https://igblade.com/@{handle}
      og:title: "{Name} - Instagram stats"

  12. ExportComments.com (comment analysis):
      Requires auth — skip

  13. Instagram comment reverse (comments reveal commenter identities):
      If we find their posts in Wayback, we can see commenters

  14. Instagram Shop:
      GET https://www.instagram.com/{handle}/shop/
      Business accounts may have shopping enabled → product catalog

  15. Instagram Direct (not for OSINT — requires auth)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


BIO_LINK_PATTERNS = [
    (r'linktr\.ee/([A-Za-z0-9_.]+)', "linktree"),
    (r'beacons\.ai/([A-Za-z0-9_.]+)', "beacons"),
    (r'bio\.site/([A-Za-z0-9_.]+)', "biosite"),
    (r'msha\.ke/([A-Za-z0-9_.]+)', "mshake"),
    (r'stan\.store/([A-Za-z0-9_.]+)', "stanstore"),
    (r'tiktok\.com/@([A-Za-z0-9_.]+)', "tiktok"),
    (r'youtube\.com/@?([A-Za-z0-9_.]+)', "youtube"),
    (r'twitter\.com/([A-Za-z0-9_]+)', "twitter"),
    (r't\.me/([A-Za-z0-9_]+)', "telegram"),
]


async def instagram_deep2(client: Client, seed: str) -> ModuleResult:
    """Instagram deep v2: og:title name extraction, bio links, Social Blade stats."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="instagram_deep2: no handle")

    findings: list[Finding] = []

    # 1. Instagram og:title for full name
    try:
        ig_resp = await client.get(
            "https://www.instagram.com/" + handle + "/",
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if ig_resp.status_code == 200:
            html = ig_resp.text

            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,300})"', html)

            if og_title_m:
                raw_title = og_title_m.group(1)
                # Instagram format: "Full Name (@handle) - Instagram photos and videos"
                name_m = re.match(r'^(.+?)\s*\(@?' + re.escape(handle) + r'\)', raw_title, re.I)
                if not name_m:
                    # Also try "Full Name on Instagram: ..."
                    name_m = re.match(r'^(.+?)\s*(?:on Instagram|•\s*Instagram)', raw_title, re.I)

                ig_name = name_m.group(1).strip() if name_m else ""

                desc = og_desc_m.group(1).strip() if og_desc_m else ""

                # Extract followers from description: "X Followers, Y Following, Z Posts"
                followers_m = re.search(r'([\d,.]+K?M?)\s*followers?', desc, re.I)
                followers = followers_m.group(1) if followers_m else ""

                if ig_name:
                    findings.append(Finding(
                        kind="account", source="instagram_deep2",
                        title="Instagram: " + ig_name + " (@" + handle + ")"
                              + (" | " + followers + " followers" if followers else ""),
                        url="https://www.instagram.com/" + handle + "/",
                        snippet="Instagram: name=" + ig_name + " desc=" + desc[:80],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "instagram"},
                    ))

                    if ig_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="instagram_deep2",
                            title="Instagram real name: " + ig_name,
                            url="https://www.instagram.com/" + handle + "/",
                            snippet="Instagram: fullname=" + ig_name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": ig_name},
                        ))

                # Extract bio links from description
                for pattern, platform in BIO_LINK_PATTERNS[:3]:
                    m = re.search(pattern, desc, re.I)
                    if m:
                        linked_handle = m.group(1)
                        findings.append(Finding(
                            kind="signal", source="instagram_deep2",
                            title="Instagram bio → " + platform + ": @" + linked_handle,
                            url="https://www.instagram.com/" + handle + "/",
                            snippet="Instagram bio: " + platform + " = @" + linked_handle,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": platform,
                                  "value": linked_handle},
                        ))

                # Extract business email
                email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', desc)
                if email_m:
                    email = email_m.group(0).lower()
                    if "example" not in email and "noreply" not in email:
                        findings.append(Finding(
                            kind="identity", source="instagram_deep2",
                            title="Instagram bio email: " + email,
                            url="https://www.instagram.com/" + handle + "/",
                            snippet="Instagram bio contains: " + email,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": email},
                            emit_lead={"kind": "email", "value": email},
                        ))
    except Exception:
        pass

    # 2. Social Blade Instagram stats
    try:
        sb_resp = await client.get(
            "https://socialblade.com/instagram/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sb_resp.status_code == 200:
            html = sb_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            if og_title_m and "socialblade" not in og_title_m.group(1).lower()[:10]:
                sb_title = og_title_m.group(1).strip()
                findings.append(Finding(
                    kind="signal", source="instagram_deep2",
                    title="Social Blade: " + sb_title[:70],
                    url="https://socialblade.com/instagram/user/" + handle,
                    snippet="Social Blade: " + sb_title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "instagram_socialblade"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="instagram_deep2: no data for: @" + handle)
    return ModuleResult(findings=findings)
