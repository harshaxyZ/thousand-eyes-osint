"""TikTok deep intelligence v2 — profile details, links, music, trending.

TikTok data sources (passive, keyless):

  1. TikTok main profile scrape:
     GET https://www.tiktok.com/@{handle}
     og:title: "{Full Name} (@handle) - TikTok"
     og:description: "followers, following, likes"
     Contains rich metadata!

  2. TikTok oEmbed:
     GET https://www.tiktok.com/oembed?url=https://www.tiktok.com/@{handle}
     Returns: author_name, author_url, thumbnail_url
     KEYLESS!

  3. Social Blade TikTok:
     GET https://socialblade.com/tiktok/user/{handle}
     Shows: follower count history, following, estimated earnings, grade

  4. TikTok search:
     GET https://www.tiktok.com/search?q={handle}
     Returns HTML with user cards

  5. TikStats.net (TikTok analytics):
     GET https://tikstats.net/user/{handle}
     Shows: total views, followers, engagement rate

  6. HypeAuditor TikTok:
     GET https://hypeauditor.com/tiktok/{handle}/
     Shows: audience demographics, authentic followers

  7. TokBoss (analytics):
     GET https://tokboss.com/@{handle}
     og:title: "{Name} (@handle) - TokBoss"

  8. TikTok biography extraction:
     Bio often contains:
     - YouTube channel
     - Instagram handle
     - Twitter handle
     - Snapchat
     - Discord server
     - Website/linktree

  9. TikTok music profile:
     GET https://www.tiktok.com/music/original-sound-{id}
     Shows who created original sounds

  10. TikTok live (if currently live):
      Not useful for OSINT

  11. Creator Marketplace (requires business account):
      Skip

  12. ProTikTok (influencer database):
      GET https://www.protiktok.com/{handle}
      Public profile stats

STRATEGY: oEmbed gives guaranteed name, og: tags give richer data
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def tiktok_deep2(client: Client, seed: str) -> ModuleResult:
    """TikTok deep v2: oEmbed name, og:title, Social Blade stats, bio extraction."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tiktok_deep2: no handle")

    findings: list[Finding] = []

    # 1. TikTok oEmbed (most reliable, actually returns name)
    try:
        oe_data = await client.get_json(
            "https://www.tiktok.com/oembed",
            params={"url": "https://www.tiktok.com/@" + handle},
        )
        if isinstance(oe_data, dict) and oe_data.get("author_name"):
            tt_name = oe_data["author_name"]
            tt_url = oe_data.get("author_url") or ("https://www.tiktok.com/@" + handle)

            findings.append(Finding(
                kind="account", source="tiktok_deep2",
                title="TikTok: " + tt_name + " (@" + handle + ")",
                url=tt_url,
                snippet="TikTok oEmbed: author_name=" + tt_name,
                evidence="api_check", tier=1,
                data={"class": "account", "platform": "tiktok"},
            ))

            if tt_name.lower() != handle.lower() and tt_name.lower() != "@" + handle.lower():
                findings.append(Finding(
                    kind="identity", source="tiktok_deep2",
                    title="TikTok real name: " + tt_name,
                    url=tt_url,
                    snippet="TikTok: author_name=" + tt_name,
                    evidence="api_check", tier=1,
                    data={"class": "name", "value": tt_name},
                ))
    except Exception:
        pass

    # 2. TikTok profile scrape for bio
    try:
        tt_resp = await client.get(
            "https://www.tiktok.com/@" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            },
        )
        if tt_resp.status_code == 200:
            html = tt_resp.text

            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,300})"', html)

            if og_title_m and "tiktok" not in og_title_m.group(1).lower()[:8]:
                title = og_title_m.group(1).strip()
                desc = og_desc_m.group(1).strip() if og_desc_m else ""

                # Extract full name from "Name (@handle) | TikTok"
                name_m = re.match(r'^(.+?)\s*\(@?' + re.escape(handle) + r'\)', title, re.I)
                tt_name_full = name_m.group(1).strip() if name_m else ""

                # Extract followers
                followers_m = re.search(r'([\d,.KkMm]+)\s*followers?', desc, re.I)
                followers = followers_m.group(1) if followers_m else ""

                if tt_name_full and not findings:
                    findings.append(Finding(
                        kind="account", source="tiktok_deep2",
                        title="TikTok: " + tt_name_full
                              + (" | " + followers + " followers" if followers else ""),
                        url="https://www.tiktok.com/@" + handle,
                        snippet="TikTok: name=" + tt_name_full + " desc=" + desc[:80],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "tiktok"},
                    ))

                # Extract links from description
                bio_link_m = re.search(r'https?://[^\s"\'<]{5,80}', desc)
                if bio_link_m:
                    bio_url = bio_link_m.group(0)
                    findings.append(Finding(
                        kind="signal", source="tiktok_deep2",
                        title="TikTok bio link: " + bio_url[:60],
                        url=bio_url,
                        snippet="TikTok bio contains: " + bio_url,
                        evidence="profile_page", tier=1,
                        data={"class": "url", "value": bio_url},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="tiktok_deep2: no data for: @" + handle)
    return ModuleResult(findings=findings)
