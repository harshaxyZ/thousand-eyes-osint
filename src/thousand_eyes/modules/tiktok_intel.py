"""TikTok deep intelligence — enhanced profile + SocialBlade + alternative APIs.

TikTok profiles contain:
  - Display name (often real first name)
  - Bio with links → Linktree/Instagram/YouTube
  - Follower count → influence signal
  - Regional indicator from content language

Enhanced approaches:
  1. Direct TikTok scrape (og:title):
     "DisplayName (@handle) on TikTok" → real name
     og:description: "X Followers · X Following · X Likes"
  2. TikTok Embeds API (keyless):
     GET https://www.tiktok.com/oembed?url=https://www.tiktok.com/@{handle}
     Returns: author_name, author_url, thumbnail_url (CDN avatar)
     This is a standard oEmbed endpoint that doesn't require auth!
  3. SocialBlade TikTok:
     GET https://socialblade.com/tiktok/user/{handle}
     Returns: estimated earnings, rank, joined date
  4. TikTok web API (some keyless data):
     GET https://www.tiktok.com/api/user/detail/?uniqueId={handle}
  5. Exolyt.com (TikTok analytics):
     GET https://exolyt.com/user/{handle} scrape
  6. TikTok Creator Marketplace info (some public data)

TikTok is especially valuable because:
  - Most popular with younger demographics
  - Many users import Instagram/YouTube handle → cross-reference
  - Bio links often reveal primary social network
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def tiktok_intel(client: Client, seed: str) -> ModuleResult:
    """TikTok deep profile via oEmbed + direct scrape."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tiktok_intel: no handle")

    findings: list[Finding] = []

    # 1. TikTok oEmbed API (keyless!)
    try:
        oembed_data = await client.get_json(
            "https://www.tiktok.com/oembed",
            params={"url": "https://www.tiktok.com/@" + handle},
            timeout=4.0,
        )
        if isinstance(oembed_data, dict) and oembed_data.get("author_name"):
            tt_name = oembed_data.get("author_name") or ""
            tt_url = oembed_data.get("author_url") or ""

            if tt_name and tt_name.lower() != ("@" + handle).lower() and tt_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="tiktok_intel",
                    title="TikTok display name: " + tt_name,
                    url=tt_url or "https://www.tiktok.com/@" + handle,
                    snippet="TikTok oEmbed author_name=" + tt_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": tt_name},
                ))
    except Exception:
        pass

    # 2. Direct TikTok page scrape (og:title)
    try:
        tt_resp = await client.get(
            "https://www.tiktok.com/@" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if tt_resp.status_code == 200:
            html = tt_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)

            profile_name = ""
            if og_title_m:
                raw = og_title_m.group(1)
                # "DisplayName (@handle) | TikTok"
                name_m = re.match(r'^([^(@]{2,80}?)\s*\(', raw)
                if name_m:
                    profile_name = name_m.group(1).strip()

            followers = ""
            bio = ""
            if og_desc_m:
                desc = og_desc_m.group(1)
                followers_m = re.search(r'([\d,.]+[KM]?)\s+Followers', desc, re.I)
                following_m = re.search(r'([\d,.]+[KM]?)\s+Following', desc, re.I)
                likes_m = re.search(r'([\d,.]+[KM]?)\s+Likes', desc, re.I)
                followers = followers_m.group(1) if followers_m else ""
                # Bio is in description after the stats line
                bio_m = re.search(r'Likes\s*[-–—|]\s*(.+)', desc, re.I)
                bio = bio_m.group(1).strip() if bio_m else desc[:100]

            if profile_name and not findings:
                findings.append(Finding(
                    kind="identity", source="tiktok_intel",
                    title="TikTok display name: " + profile_name
                          + (" (" + followers + " followers)" if followers else ""),
                    url="https://www.tiktok.com/@" + handle,
                    snippet="TikTok name=" + profile_name + " followers=" + followers,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": profile_name},
                ))

            if followers and not any(f.kind == "account" for f in findings):
                findings.append(Finding(
                    kind="signal", source="tiktok_intel",
                    title="TikTok @" + handle + ": " + followers + " followers",
                    url="https://www.tiktok.com/@" + handle,
                    snippet="TikTok metrics: followers=" + followers,
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "tt_followers=" + followers},
                ))

            # Email in bio
            if bio:
                emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', bio)
                for em in emails[:1]:
                    em_lower = em.lower()
                    findings.append(Finding(
                        kind="identity", source="tiktok_intel",
                        title="Email in TikTok bio: " + em_lower,
                        url="https://www.tiktok.com/@" + handle,
                        snippet="Email from TikTok bio: " + em_lower,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em_lower},
                        emit_lead={"kind": "email", "value": em_lower},
                    ))

            # Bio links
            bio_urls = re.findall(r'https?://[^\s"\'<>]{5,100}', html[:5000])
            for url in bio_urls[:1]:
                if "tiktok.com" not in url:
                    findings.append(Finding(
                        kind="signal", source="tiktok_intel",
                        title="TikTok bio link: " + url[:60],
                        url=url,
                        snippet="TikTok bio URL=" + url,
                        evidence="profile_page", tier=2,
                        data={"class": "webmention", "value": url},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="tiktok_intel: no data for: " + handle)
    return ModuleResult(findings=findings)
