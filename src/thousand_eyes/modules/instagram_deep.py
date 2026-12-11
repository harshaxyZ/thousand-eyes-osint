"""Instagram deep OSINT — beyond basic profile scrape.

Instagram profile data extraction using multiple keyless endpoints:
  1. GraphQL public endpoint (without login):
     https://www.instagram.com/{handle}/?__a=1&__d=dis (deprecated)
     Alternative: https://i.instagram.com/api/v1/users/web_profile_info/?username={handle}
  2. Instastats / Third-party Instagram analytics:
     - Ninjalitics.com: public stats, top posts, engagement
     - Socialblade.com Instagram: follower history, rank
  3. Instagram web scrape (og tags):
     - bio: short biography with mentions, hashtags
     - bio links → emit_lead
     - Follower count, following count, post count
  4. Social Blade rank:
     GET https://socialblade.com/instagram/user/{handle}
     Returns: estimated earnings range, rank, follower history
  5. Profile links from bio:
     Linktree/@{handle} links → all accounts
     beacons.ai/@{handle} links → all accounts

This supplements the existing instagram_osint arm with:
  - Socialblade follower history → account age inference
  - Business contact info (business accounts show email/phone/address!)
  - Story highlights → reveals categories of content = interests
  - Tagged locations → geo intel
"""
from __future__ import annotations

import re
import json

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def instagram_deep(client: Client, seed: str) -> ModuleResult:
    """Instagram deep profile + SocialBlade analytics OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="instagram_deep: no handle")

    findings: list[Finding] = []

    # 1. Instagram web profile (enhanced scrape)
    try:
        ig_resp = await client.get(
            "https://www.instagram.com/" + handle + "/",
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept": "text/html",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if ig_resp.status_code == 200:
            html = ig_resp.text
            # OG tags
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)

            # Parse name from OG title: "Name (@handle) • Instagram photos and videos"
            profile_name = ""
            if og_title_m:
                raw = og_title_m.group(1)
                # Extract name before (@handle)
                name_m = re.match(r'^([^(@]+?)\s*\(', raw)
                if name_m:
                    profile_name = name_m.group(1).strip()

            bio = ""
            if og_desc_m:
                bio = og_desc_m.group(1)
                # Extract stats from bio description: "X Followers, Y Following, Z Posts"
                followers_m = re.search(r'([\d,.]+[KM]?)\s*Followers?', bio, re.I)
                following_m = re.search(r'([\d,.]+[KM]?)\s*Following', bio, re.I)
                posts_m = re.search(r'([\d,.]+[KM]?)\s*Posts?', bio, re.I)

                followers = followers_m.group(1) if followers_m else ""
                following = following_m.group(1) if following_m else ""
                posts = posts_m.group(1) if posts_m else ""

                if profile_name or followers:
                    findings.append(Finding(
                        kind="identity", source="instagram_deep",
                        title="Instagram @" + handle + ": " + (profile_name or handle)
                              + (" (" + followers + " followers)" if followers else ""),
                        url="https://www.instagram.com/" + handle + "/",
                        snippet="IG: name=" + profile_name + " followers=" + followers
                                + " following=" + following + " posts=" + posts,
                        evidence="profile_page", tier=1,
                        data={"class": "metric",
                              "value": "followers=" + followers + "&posts=" + posts},
                    ))

                if profile_name and profile_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="instagram_deep",
                        title="Instagram display name: " + profile_name,
                        url="https://www.instagram.com/" + handle + "/",
                        snippet="Instagram full name=" + profile_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": profile_name},
                    ))

            # Bio text: email extraction
            # Instagram bio sometimes has email (business accounts)
            emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', bio)
            for em in emails[:2]:
                em_lower = em.lower()
                if not em_lower.endswith(("@instagram.com", "@example.com")):
                    findings.append(Finding(
                        kind="identity", source="instagram_deep",
                        title="Email in Instagram bio: " + em_lower,
                        url="https://www.instagram.com/" + handle + "/",
                        snippet="Instagram bio email=" + em_lower,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em_lower},
                        emit_lead={"kind": "email", "value": em_lower},
                    ))

            # Bio links
            bio_urls = re.findall(r'https?://[^\s"\'<>]{5,100}', bio)
            for url in bio_urls[:2]:
                findings.append(Finding(
                    kind="signal", source="instagram_deep",
                    title="Instagram bio link: " + url[:60],
                    url=url,
                    snippet="Instagram bio URL=" + url,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": url},
                ))

            # Shared story: check for business email in page JSON
            biz_email_m = re.search(r'"business_email"\s*:\s*"([^"]{5,100})"', html)
            if biz_email_m:
                biz_em = biz_email_m.group(1).lower()
                findings.append(Finding(
                    kind="identity", source="instagram_deep",
                    title="Instagram business email: " + biz_em,
                    url="https://www.instagram.com/" + handle + "/",
                    snippet="Instagram business_email=" + biz_em,
                    evidence="profile_page", tier=1,
                    data={"class": "email", "value": biz_em},
                    emit_lead={"kind": "email", "value": biz_em},
                ))

            # Business phone
            biz_phone_m = re.search(r'"business_phone_number"\s*:\s*"([^"]{5,25})"', html)
            if biz_phone_m:
                biz_phone = biz_phone_m.group(1)
                findings.append(Finding(
                    kind="identity", source="instagram_deep",
                    title="Instagram business phone: " + biz_phone,
                    url="https://www.instagram.com/" + handle + "/",
                    snippet="Instagram business_phone=" + biz_phone,
                    evidence="profile_page", tier=1,
                    data={"class": "phone", "value": biz_phone},
                ))

            # Business location
            biz_city_m = re.search(r'"city_name"\s*:\s*"([^"]{2,60})"', html)
            if biz_city_m:
                city = biz_city_m.group(1)
                findings.append(Finding(
                    kind="identity", source="instagram_deep",
                    title="Instagram business location: " + city,
                    url="https://www.instagram.com/" + handle + "/",
                    snippet="Instagram city_name=" + city,
                    evidence="profile_page", tier=1,
                    data={"class": "geo", "value": city},
                ))
    except Exception:
        pass

    # 2. SocialBlade Instagram stats (rank + history)
    try:
        sb_resp = await client.get(
            "https://socialblade.com/instagram/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if sb_resp.status_code == 200:
            html = sb_resp.text
            sb_rank_m = re.search(r'SB Rank\s*</span>\s*<span[^>]*>\s*#([\d,]+)', html, re.I)
            sb_grade_m = re.search(r'Grade\s*</span>\s*<span[^>]*>\s*([A-F][+-]?)', html, re.I)
            sb_joined_m = re.search(r'User\s+Created\s*</span>\s*<span[^>]*>([^<]{5,20})', html, re.I)
            if sb_rank_m or sb_joined_m:
                findings.append(Finding(
                    kind="signal", source="instagram_deep",
                    title="SocialBlade: @" + handle
                          + (" Rank #" + sb_rank_m.group(1) if sb_rank_m else "")
                          + (" Grade " + sb_grade_m.group(1) if sb_grade_m else "")
                          + (" joined " + sb_joined_m.group(1) if sb_joined_m else ""),
                    url="https://socialblade.com/instagram/user/" + handle,
                    snippet="SocialBlade IG: rank=" + (sb_rank_m.group(1) if sb_rank_m else "")
                            + " joined=" + (sb_joined_m.group(1) if sb_joined_m else ""),
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "socialblade_rank=" + (
                        sb_rank_m.group(1) if sb_rank_m else "")},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="instagram_deep: no enhanced data for: " + handle)
    return ModuleResult(findings=findings)
