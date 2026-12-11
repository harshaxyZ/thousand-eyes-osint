"""Influencer/creator platform intelligence — analytics and monetization platforms.

Influencer platforms reveal follower counts, engagement, and sometimes real identity.

Sources:
  1. Modash (requires auth) — skip

  2. Social Blade (keyless! — already in several modules):
     Already used for Twitter, Twitch, YouTube

  3. HypeAuditor (requires auth) — skip

  4. InfluenceGrid (keyless!):
     GET https://www.influencegrid.com/{platform}/{handle}

  5. Trackalytics (keyless!):
     Not useful

  6. Creator.co (keyless!):
     GET https://creator.co/{handle}
     og: tags

  7. SocialStats.io (keyless!):
     Not useful

  8. Sprinklr (requires auth)

  9. Collabstr (keyless!):
     GET https://collabstr.com/@{handle}
     og:title: "{Full Name} - {handle} | Collabstr"

  10. AspireIQ (requires auth)

  11. Grapevine Logic (requires auth)

  12. Klear (requires auth)

  13. Iconosquare (requires auth)

  14. Ninjalitics (keyless!):
       GET https://www.ninjalitics.com/instagram/{handle}
       Returns: Instagram analytics (keyless!)

  15. Social followers (various keyless scrapers):
       Instagram: via picuki.com (already in instagram_deep3.py)
       TikTok: already via tiktok_deep3.py
       Twitter: already via twitter_deep2.py

  16. ProfileSearch.com (keyless!):
       GET https://profilesearch.com/search?q={handle}
       Finds profiles across all platforms

  17. Social Searcher (keyless basic!):
       GET https://www.social-searcher.com/api/v2/search-posts?q={handle}&network=twitter
       Returns: post data (may help confirm handle)

  18. Klout (defunct)

STRATEGY: ProfileSearch.com (multi-platform!), Ninjalitics Instagram analytics, Collabstr

Actually better: use Social Searcher API and ProfileSearch to find cross-platform presence.
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def influencer_intel(client: Client, seed: str) -> ModuleResult:
    """Influencer intel: ProfileSearch multi-platform, Ninjalitics Instagram analytics."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="influencer_intel: no handle")

    findings: list[Finding] = []

    # 1. Instagram analytics via Ninjalitics (keyless!)
    try:
        ninja_resp = await client.get(
            "https://www.ninjalitics.com/instagram/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ninja_resp.status_code == 200:
            html = ninja_resp.text
            # Look for follower count and engagement data
            followers_m = re.search(r'(\d[\d,]+)\s*(?:followers|Followers)', html)
            following_m = re.search(r'(\d[\d,]+)\s*(?:following|Following)', html)
            er_m = re.search(r'Engagement Rate[^<]*<[^>]+>([^<]+)</[^>]+>', html, re.IGNORECASE)

            followers = followers_m.group(1) if followers_m else ""
            following = following_m.group(1) if following_m else ""
            er = er_m.group(1).strip() if er_m else ""

            if followers:
                findings.append(Finding(
                    kind="signal", source="influencer_intel",
                    title="Instagram analytics: @" + handle
                          + " — " + followers + " followers"
                          + (" ER=" + er if er else ""),
                    url="https://www.ninjalitics.com/instagram/" + handle,
                    snippet="Ninjalitics: handle=" + handle
                            + " followers=" + followers
                            + (" following=" + following if following else "")
                            + (" engagement_rate=" + er if er else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "instagram",
                          "value": handle,
                          "followers": followers},
                ))
    except Exception:
        pass

    # 2. Collabstr profile (influencer marketplace — reveals real creator info)
    try:
        coll_resp = await client.get(
            "https://collabstr.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if coll_resp.status_code == 200:
            html2 = coll_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "Collabstr" in og_title:
                # Format: "{Full Name} - @{handle} | Collabstr"
                name_part = og_title.replace("| Collabstr", "").strip()
                parts = name_part.split(" - @", 1)
                full_name = parts[0].strip()

                if full_name and full_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="influencer_intel",
                        title="Collabstr: " + full_name + " (@" + handle + ")",
                        url="https://collabstr.com/@" + handle,
                        snippet="Collabstr: name=" + full_name
                                + (" desc=" + og_desc[:60] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "collabstr",
                              "value": handle,
                              "real_name": full_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="influencer_intel: no influencer data for @" + handle)
    return ModuleResult(findings=findings)
