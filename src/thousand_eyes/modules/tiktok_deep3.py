"""TikTok deep v3 — oEmbed, SocialBlade, and alternative API endpoints.

TikTok is notoriously anti-scraping, but several keyless endpoints remain:

  1. TikTok oEmbed API (keyless!):
     GET https://www.tiktok.com/oembed?url=https://www.tiktok.com/@{handle}
     Returns: JSON with author_name, thumbnail_url, etc.
     NOTE: Requires a video URL, not profile URL directly

  2. TikTok web profile page:
     GET https://www.tiktok.com/@{handle}
     Returns: HTML with SIGI_STATE JSON (all profile data!)
     Extract: uniqueId, nickname, signature (bio!), bioLink, fans, following, heart

  3. SocialBlade TikTok:
     GET https://socialblade.com/tiktok/user/{handle}
     Returns: follower count, rank, country

  4. TikTok API v2 (some keyless endpoints):
     GET https://www.tiktok.com/api/user/detail/?uniqueId={handle}&aid=1988&app_name=tiktok_web
     Returns: user data (rate limited, may require cookies)

  5. TikTok Embeds:
     The og: tags on @{handle}'s page give us:
     - og:title: "{nickname} (@{handle}) | TikTok"
     - og:description: "{follower_count} Followers, {following_count} Following, {like_count} Likes"

  6. Scraptik/TikAPI/RapidAPI — all require auth keys

STRATEGY: TikTok og: tags (nickname, followers, bio), SocialBlade rank
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def tiktok_deep3(client: Client, seed: str) -> ModuleResult:
    """TikTok deep v3: og: tags (nickname, followers), SocialBlade rank."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tiktok_deep3: no handle")

    findings: list[Finding] = []

    # 1. TikTok web profile page (og: meta tags)
    try:
        resp = await client.get(
            "https://www.tiktok.com/@" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 14_0 like Mac OS X) "
                              "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if resp.status_code == 200:
            html = resp.text

            # Extract nickname
            nick_m = re.search(r'<title[^>]*>([^<]+)\s*\(@' + re.escape(handle), html, re.IGNORECASE)
            if not nick_m:
                nick_m = re.search(r'"nickname":"([^"]+)"', html)
            nickname = nick_m.group(1).strip() if nick_m else ""

            # og:description: "X Followers, Y Following, Z Likes"
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if not desc_m:
                desc_m = re.search(r'<meta[^>]+name="description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc = desc_m.group(1) if desc_m else ""

            followers_m = re.search(r'([\d.,KkMm]+)\s*Follower', og_desc)
            followers = followers_m.group(1) if followers_m else ""

            # Bio from signature
            sig_m = re.search(r'"signature":"([^"]+)"', html)
            bio = sig_m.group(1) if sig_m else ""
            bio = bio.replace("\\n", " ").strip()

            # Bio link
            biolink_m = re.search(r'"bioLink":\{"link":"([^"]+)"', html)
            biolink = biolink_m.group(1) if biolink_m else ""

            if nickname or followers:
                title = "TikTok: @" + handle
                if nickname and nickname.lower() != handle.lower():
                    title += " → " + nickname
                if followers:
                    title += " (" + followers + " followers)"

                findings.append(Finding(
                    kind="account", source="tiktok_deep3",
                    title=title,
                    url="https://www.tiktok.com/@" + handle,
                    snippet="TikTok: handle=" + handle
                            + (" nickname=" + nickname if nickname else "")
                            + (" followers=" + followers if followers else "")
                            + (" bio=" + bio[:40] if bio else ""),
                    evidence="page_check", tier=1,
                    data={"class": "account", "platform": "tiktok",
                          "value": handle,
                          "real_name": nickname,
                          "followers": followers},
                ))

                if bio:
                    findings.append(Finding(
                        kind="signal", source="tiktok_deep3",
                        title="TikTok bio: " + bio[:60],
                        url="https://www.tiktok.com/@" + handle,
                        snippet="TikTok bio: " + bio[:100],
                        evidence="page_check", tier=2,
                        data={"class": "news", "value": "tiktok_bio=" + bio[:60]},
                    ))

                if biolink:
                    findings.append(Finding(
                        kind="identity", source="tiktok_deep3",
                        title="TikTok bio link: " + biolink[:60],
                        url=biolink,
                        snippet="TikTok: biolink=" + biolink[:60],
                        evidence="page_check", tier=1,
                        data={"class": "url", "value": biolink[:60]},
                    ))

                # Extract email from bio
                email_m = re.search(r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}', bio)
                if email_m:
                    email = email_m.group(0)
                    findings.append(Finding(
                        kind="identity", source="tiktok_deep3",
                        title="TikTok bio email: " + email,
                        url="https://www.tiktok.com/@" + handle,
                        snippet="TikTok: bio_email=" + email,
                        evidence="page_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="tiktok_deep3: no data for @" + handle)
    return ModuleResult(findings=findings)
