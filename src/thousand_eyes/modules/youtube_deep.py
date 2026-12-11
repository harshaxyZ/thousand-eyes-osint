"""YouTube deep intelligence — channel details, about page, linked accounts.

YouTube is a GOLD mine for OSINT:

  1. YouTube Channel API (keyless!):
     GET https://www.youtube.com/@{handle}
     og:title: "Channel Name - YouTube"
     Contains: subscriber count, channel description, links!

  2. YouTube channel search:
     GET https://www.youtube.com/results?search_query={handle}&sp=EgIQAg%3D%3D
     (search type=channel filter)

  3. YouTube channel About page (huge OSINT!):
     GET https://www.youtube.com/@{handle}/about
     Contains: description, links section → ALL linked social media!
     The "Links" section on YouTube About page lists:
     - Twitter/X, Instagram, TikTok, Facebook, website, etc.
     This is a goldmine — people link everything here!

  4. YouTube Data API v3 (requires key — skip keyless):
     GET https://www.googleapis.com/youtube/v3/search?q={handle}&type=channel
     (KEY REQUIRED)

  5. yt-dlp channel info (keyless via JSON endpoint):
     GET https://www.youtube.com/channel/{channel_id}/about
     Initial data JSON embed in page

  6. Social Blade YouTube stats (keyless!):
     GET https://socialblade.com/youtube/channel/{channel_id}
     Returns: subscriber count, view count, monthly earnings estimate (!)

  7. YouTube channel handle → channel ID:
     GET https://www.youtube.com/@{handle}
     Parse: "channelId" from JSON embed

  8. yt.be (YouTube channel short link):
     GET https://www.youtube.com/@{handle}
     → channelURL in page data

  9. PewDiePie scraping pattern:
     The JSON in YouTube pages is embedded in window["ytInitialData"]
     Parse: title, description, links, channel ID, subscriber count

STRATEGY: og:title + JSON ytInitialData parsing (channel ID, links section!)
"""
from __future__ import annotations

import json
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def youtube_deep(client: Client, seed: str) -> ModuleResult:
    """YouTube deep: channel About page, linked accounts, channel ID extraction."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="youtube_deep: no handle")

    findings: list[Finding] = []

    # 1. YouTube channel page — og:title + embedded JSON
    try:
        yt_resp = await client.get(
            "https://www.youtube.com/@" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if yt_resp.status_code == 200:
            html = yt_resp.text

            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_title = og_title_m.group(1).strip() if og_title_m else ""

            # Remove " - YouTube" suffix
            channel_name = re.sub(r'\s*-\s*YouTube\s*$', '', og_title).strip()

            # Extract channel ID from page
            channel_id_m = re.search(r'"channelId"\s*:\s*"(UC[A-Za-z0-9_-]{22})"', html)
            channel_id = channel_id_m.group(1) if channel_id_m else ""

            if channel_name or channel_id:
                findings.append(Finding(
                    kind="account", source="youtube_deep",
                    title="YouTube: " + (channel_name or ("@" + handle))
                          + (" [" + channel_id + "]" if channel_id else ""),
                    url="https://www.youtube.com/@" + handle,
                    snippet="YouTube: channel_name=" + channel_name
                            + (" channel_id=" + channel_id if channel_id else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "youtube",
                          "channel_id": channel_id, "channel_name": channel_name},
                ))

                if channel_name and channel_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="youtube_deep",
                        title="YouTube channel name: " + channel_name,
                        url="https://www.youtube.com/@" + handle,
                        snippet="YouTube: og:title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": channel_name},
                    ))

            # Try to extract ytInitialData JSON (contains description + links)
            # YouTube embeds this as: var ytInitialData = {...};
            ytdata_m = re.search(r'var ytInitialData\s*=\s*(\{.{200,50000}?\})\s*;', html, re.S)
            if ytdata_m:
                try:
                    ytdata = json.loads(ytdata_m.group(1))

                    # Navigate: header → pageHeaderRenderer → content → pageHeaderViewModel
                    # → description → content (channel description text)
                    # Try to find description
                    desc_matches = re.findall(r'"description"\s*:\s*\{"content"\s*:\s*"([^"]{10,500})"', html)
                    if desc_matches:
                        desc = desc_matches[0]
                        # Email in description
                        email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', desc)
                        if email_m:
                            email = email_m.group(0).lower()
                            if "noreply" not in email and "example" not in email:
                                findings.append(Finding(
                                    kind="identity", source="youtube_deep",
                                    title="YouTube description email: " + email,
                                    url="https://www.youtube.com/@" + handle,
                                    snippet="YouTube desc: " + desc[:60],
                                    evidence="profile_page", tier=1,
                                    data={"class": "email", "value": email},
                                    emit_lead={"kind": "email", "value": email},
                                ))

                    # Find externalLinks / channelExternalLinks
                    links_matches = re.findall(r'"url"\s*:\s*"(https?://[^"]{5,80})"', html)
                    social_links = []
                    for link in links_matches:
                        if any(sn in link.lower() for sn in
                               ["twitter", "instagram", "tiktok", "facebook", "linkedin", "github", "twitch"]):
                            social_links.append(link)
                    social_links = list(dict.fromkeys(social_links))[:5]

                    for link in social_links:
                        link_m = re.search(r'(twitter|instagram|tiktok|facebook|linkedin|github|twitch)\.com/(?:@|in/)?([A-Za-z0-9_.-]{2,40})', link, re.I)
                        if link_m:
                            platform = link_m.group(1).lower()
                            linked_handle = link_m.group(2)
                            if linked_handle.lower() not in ("share", "intent", "home"):
                                findings.append(Finding(
                                    kind="signal", source="youtube_deep",
                                    title="YouTube → " + platform + ": @" + linked_handle,
                                    url=link,
                                    snippet="YouTube channel links: " + platform + "=" + linked_handle,
                                    evidence="profile_page", tier=1,
                                    data={"class": "account", "platform": platform,
                                          "value": linked_handle},
                                ))
                except Exception:
                    pass
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="youtube_deep: no YouTube data for: @" + handle)
    return ModuleResult(findings=findings)
