"""YouTube deep intelligence — channel owner identity, social links, real names.

YouTube channel pages embed rich identity data:
  1. Channel "About" tab:
     GET https://www.youtube.com/@{handle}/about
     Contains: description (email extraction!), joined date, country,
     total views, subscriber count
     JSON-LD @type Organization/Person: name, description, url

  2. YouTube Data API v3 (keyless search endpoint):
     GET https://www.googleapis.com/youtube/v3/channels?
         forHandle={handle}&part=snippet,statistics&key={api_key}
     Requires API key — but oEmbed is keyless!

  3. YouTube oEmbed (keyless!):
     GET https://www.youtube.com/oembed?url=https://www.youtube.com/@{handle}&format=json
     Returns: title (channel name!), author_name, author_url

  4. Channel RSS feed (keyless!):
     GET https://www.youtube.com/feeds/videos.xml?user={handle}
     Returns: channel name, most recent video titles + dates
     The feed is Atom XML: title, author/name, entry titles, published dates

  5. Social links from YouTube channel description:
     Email pattern → emit_lead
     Instagram/Twitter/TikTok links in description
     Linktree → chains to more profiles

  6. Shorts monetization page (some creators show email):
     Contact email in "About" tab is opt-in shown to logged-in users
     But many creators mention email in description for collab requests

  7. SocialBlade YouTube stats:
     GET https://socialblade.com/youtube/channel/{channel_id}
     Returns: grade, estimated earnings range, monthly views
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def youtube_deep(client: Client, seed: str) -> ModuleResult:
    """YouTube channel intelligence via oEmbed, RSS feed, and About page."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="youtube_deep: no handle")

    findings: list[Finding] = []

    # 1. YouTube oEmbed (keyless, reliable)
    yt_name = ""
    try:
        oembed = await client.get_json(
            "https://www.youtube.com/oembed",
            params={"url": "https://www.youtube.com/@" + handle, "format": "json"},
            timeout=4.0,
        )
        if isinstance(oembed, dict) and oembed.get("author_name"):
            yt_name = oembed.get("author_name") or ""
            yt_url = oembed.get("author_url") or ("https://www.youtube.com/@" + handle)
            if yt_name and yt_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="youtube_deep",
                    title="YouTube channel name: " + yt_name,
                    url=yt_url,
                    snippet="YouTube oEmbed: author_name=" + yt_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": yt_name},
                ))
    except Exception:
        pass

    # 2. YouTube channel RSS feed (keyless, returns XML)
    try:
        rss_resp = await client.get(
            "https://www.youtube.com/feeds/videos.xml",
            params={"user": handle},
            timeout=4.0,
            follow_redirects=True,
        )
        if rss_resp.status_code == 200:
            xml_text = rss_resp.text
            try:
                root = ET.fromstring(xml_text)
                ns = {"atom": "http://www.w3.org/2005/Atom",
                      "yt": "http://www.youtube.com/xml/schemas/2015"}
                # Channel title
                title_el = root.find("atom:title", ns)
                channel_id_el = root.find("yt:channelId", ns)
                author_el = root.find("atom:author/atom:name", ns)
                channel_title = (title_el.text or "") if title_el is not None else ""
                channel_id = (channel_id_el.text or "") if channel_id_el is not None else ""
                author_name = (author_el.text or "") if author_el is not None else ""

                # Video entries
                entries = root.findall("atom:entry", ns)
                video_titles = []
                oldest_date = ""
                for entry in entries[:5]:
                    t = entry.find("atom:title", ns)
                    p = entry.find("atom:published", ns)
                    if t is not None and t.text:
                        video_titles.append(t.text)
                    if p is not None and p.text:
                        d = p.text[:10]
                        if not oldest_date or d < oldest_date:
                            oldest_date = d

                display_name = channel_title or author_name
                if display_name and display_name not in {f.data.get("value") for f in findings
                                                         if f.data.get("class") == "name"}:
                    if not findings:
                        findings.append(Finding(
                            kind="identity", source="youtube_deep",
                            title="YouTube channel: " + display_name
                                  + (" (ID: " + channel_id + ")" if channel_id else ""),
                            url="https://www.youtube.com/@" + handle,
                            snippet="YouTube RSS: channel=" + display_name + " id=" + channel_id,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": "youtube"},
                        ))

                if video_titles:
                    findings.append(Finding(
                        kind="signal", source="youtube_deep",
                        title="YouTube: " + str(len(entries)) + " public videos"
                              + (" (oldest post: " + oldest_date + ")" if oldest_date else ""),
                        url="https://www.youtube.com/@" + handle + "/videos",
                        snippet="YouTube videos: " + " | ".join(video_titles[:3]),
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "yt_video_count=" + str(len(entries))},
                    ))
            except ET.ParseError:
                pass
    except Exception:
        pass

    # 3. About page scrape
    try:
        about_resp = await client.get(
            "https://www.youtube.com/@" + handle + "/about",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if about_resp.status_code == 200:
            html = about_resp.text
            # Subscriber count
            subs_m = re.search(r'"subscriberCountText"[^}]*?"simpleText"\s*:\s*"([^"]{2,30})"', html)
            views_m = re.search(r'"viewCountText"[^}]*?"simpleText"\s*:\s*"([^"]{2,30})"', html)
            joined_m = re.search(r'Joined\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})', html)
            country_m = re.search(r'"country"[^}]*?"simpleText"\s*:\s*"([A-Za-z][\w\s]{1,30})"', html)

            subs = subs_m.group(1) if subs_m else ""
            views = views_m.group(1) if views_m else ""
            joined = joined_m.group(1) if joined_m else ""
            country = country_m.group(1) if country_m else ""

            if subs or joined:
                findings.append(Finding(
                    kind="signal", source="youtube_deep",
                    title="YouTube @" + handle + ": "
                          + (subs + " subs" if subs else "")
                          + (" | joined " + joined if joined else "")
                          + (" | " + country if country else ""),
                    url="https://www.youtube.com/@" + handle + "/about",
                    snippet="YouTube about: subs=" + subs + " views=" + views
                            + " joined=" + joined + " country=" + country,
                    evidence="profile_page", tier=1,
                    data={"class": "metric", "value": "yt_subs=" + subs},
                ))

            # Email in description/about
            emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', html)
            for em in emails[:2]:
                em_lower = em.lower()
                if not em_lower.endswith((
                        "@youtube.com", "@google.com", "@example.com",
                        "@gmail.com" if handle.lower() == "gmail" else "")):
                    findings.append(Finding(
                        kind="identity", source="youtube_deep",
                        title="Email in YouTube about: " + em_lower,
                        url="https://www.youtube.com/@" + handle + "/about",
                        snippet="Email from YouTube channel about tab: " + em_lower,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em_lower},
                        emit_lead={"kind": "email", "value": em_lower},
                    ))
                    break
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="youtube_deep: no data for: " + handle)
    return ModuleResult(findings=findings)
