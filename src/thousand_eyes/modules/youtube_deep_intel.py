"""YouTube deep intelligence — channel data, real name, and social links.

YouTube is owned by Google. Public channels are rich OSINT sources.

Sources:
  1. YouTube channel page (keyless!):
     GET https://www.youtube.com/@{handle}
     og:title: "{Channel Name}" ← sometimes real name
     og:description: about text
     Subscriber count: in page JSON

  2. YouTube Data API v3 (requires API key):
     GET https://www.googleapis.com/youtube/v3/channels?part=snippet&forHandle={handle}&key=...
     Returns: publishedAt, description, country, customUrl, thumbnails, statistics

  3. noxinfluencer.com (YouTube analytics — keyless!):
     GET https://noxinfluencer.com/youtube/channel-ana/{channelId}
     Returns: subscriber count, rank, genre

  4. Social Blade (YouTube analytics — keyless!):
     GET https://socialblade.com/youtube/channel/{channelId}
     Returns: subscribers, monthly rank, estimated earnings

  5. YouTube channel about tab (keyless!):
     GET https://www.youtube.com/@{handle}/about
     Returns: joined date, country, website (linked!), social links!

  6. YouTube stats:
     GET https://www.youtube.com/channel/{channelId}
     og:url has the channel ID

  7. Direct channel About page JSON:
     YouTube embeds JSON+LD or ytInitialData in script tags
     ytInitialData has: channelMetadataRenderer > { title, description, keywords, country }
     tabRenderer > aboutChannelRenderer > { links: [...] } ← WEBSITE + SOCIAL LINKS!

STRATEGY: /about tab → extract ytInitialData → website, social links, subscriber count, country, joined date
"""
from __future__ import annotations

import json
import re

from ..http import Client
from ..models import Finding, ModuleResult


def _extract_yt_data(html: str) -> dict:
    """Extract ytInitialData from YouTube page."""
    m = re.search(r'var ytInitialData\s*=\s*(\{.+?\});\s*</script>', html, re.DOTALL)
    if not m:
        m = re.search(r'window\["ytInitialData"\]\s*=\s*(\{.+?\});\s*', html, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass
    return {}


async def youtube_deep_intel(client: Client, seed: str) -> ModuleResult:
    """YouTube deep intel: about page (website + social links + country + joined date!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="youtube_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. YouTube @handle main page
    try:
        yt_resp = await client.get(
            "https://www.youtube.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept-Language": "en-US,en;q=0.9"},
        )
        if yt_resp.status_code == 200:
            html = yt_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_url_m = re.search(r'<meta[^>]+property="og:url"[^>]+content="([^"]+)"', html, re.IGNORECASE)

            yt_name = (og_title_m.group(1).replace(" - YouTube", "").strip()
                       if og_title_m else "")
            yt_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            channel_url = og_url_m.group(1) if og_url_m else ""

            # Try to extract subscriber count from canonical page data
            subs_m = re.search(r'"subscriberCountText"[^}]*"simpleText"[^}]*"([^"]+)"', html)
            subs = subs_m.group(1) if subs_m else ""

            if yt_name and yt_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="signal", source="youtube_deep_intel",
                    title="YouTube: @" + handle + " → " + yt_name
                          + (" (" + subs + ")" if subs else ""),
                    url=channel_url or "https://www.youtube.com/@" + handle,
                    snippet="YouTube: handle=" + handle
                            + " name=" + yt_name
                            + (" subs=" + subs if subs else "")
                            + (" desc=" + yt_desc[:40] if yt_desc else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "youtube",
                          "value": handle, "channel_name": yt_name},
                ))
    except Exception:
        pass

    # 2. YouTube /about tab → website + social links + country + joined
    try:
        about_resp = await client.get(
            "https://www.youtube.com/@" + handle + "/about",
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept-Language": "en-US,en;q=0.9"},
        )
        if about_resp.status_code == 200:
            html2 = about_resp.text
            # Extract external links from page data
            links = re.findall(r'"title"\s*:\s*"([^"]+)"[^}]*"url"\s*:\s*"(https?://[^"]+)"', html2)
            social_links = []
            for lnk_title, lnk_url in links[:5]:
                if "youtube.com" not in lnk_url:
                    social_links.append(lnk_title + "=" + lnk_url[:40])

            country_m = re.search(r'"country"\s*:\s*"([^"]+)"', html2)
            joined_m = re.search(r'"joinedDateText"[^}]*"runs"[^}]*"text"\s*:\s*"([^"]+)"', html2)

            country = country_m.group(1) if country_m else ""
            joined = joined_m.group(1) if joined_m else ""

            if country or social_links:
                findings.append(Finding(
                    kind="signal", source="youtube_deep_intel",
                    title="YouTube About: @" + handle
                          + (" (" + country + ")" if country else "")
                          + (" links=" + str(len(social_links)) if social_links else ""),
                    url="https://www.youtube.com/@" + handle + "/about",
                    snippet="YouTube about: handle=" + handle
                            + (" country=" + country if country else "")
                            + (" joined=" + joined if joined else "")
                            + (" links=" + " ".join(social_links) if social_links else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "youtube",
                          "value": handle,
                          "country": country,
                          "social_links": social_links},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="youtube_deep_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
