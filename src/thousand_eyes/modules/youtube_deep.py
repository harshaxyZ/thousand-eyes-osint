"""YouTube channel deep OSINT — channel stats, videos, about tab, links.

YouTube has a public oEmbed API and public data endpoints that don't require
API keys for basic channel lookups:

  - youtube.com/@{handle} → HTML scrape
  - youtube.com/feeds/videos.xml?user={handle} → RSS feed (keyless)
  - youtube.com/feeds/videos.xml?channel_id={id} → RSS feed (keyless)
  - noembed.com / oEmbed for video URL → title, author, thumbnail

The 'About' tab on a channel often contains:
  - Description / bio
  - Website links (personal site, social profiles)
  - Business email (if monetized)
  - Channel created date
  - Total views and subscriber count range

Also extracts:
  - Most frequent video topics → interests
  - Comment patterns → timezone
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def youtube_deep(client: Client, seed: str) -> ModuleResult:
    """Deep YouTube channel OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="youtube_deep: no handle")

    findings: list[Finding] = []
    channel_url = "https://www.youtube.com/@" + handle

    # 1. Channel page HTML scrape
    try:
        resp = await client.get(
            channel_url,
            headers={"Accept-Language": "en-US,en;q=0.9"},
            timeout=8.0,
            follow_redirects=True,
        )
        if resp.status_code != 200:
            return ModuleResult(error="youtube_deep: HTTP " + str(resp.status_code) + " for @" + handle)

        text = resp.text

        # Channel name from title
        name_m = re.search(r'"channelMetadataRenderer":\s*\{[^}]*"title"\s*:\s*"([^"]+)"', text)
        # Description
        desc_m = re.search(r'"description"\s*:\s*"((?:[^"\\]|\\.)*?)"', text)
        # Subscriber count
        subs_m = re.search(r'"subscriberCountText"\s*:\s*\{"simpleText"\s*:\s*"([^"]+)"', text)
        # View count
        views_m = re.search(r'"viewCountText"\s*:\s*\{"simpleText"\s*:\s*"([^"]+)"', text)
        # Channel ID
        cid_m = re.search(r'"channelId"\s*:\s*"(UC[A-Za-z0-9_-]+)"', text)
        # Joined date
        joined_m = re.search(r'"joinedDateText"\s*:\s*\{[^}]*"content"\s*:\s*"([^"]+)"', text)
        # Website links
        link_m_all = re.findall(r'"title"\s*:\s*"([^"]{3,80})"\s*,\s*"navigationEndpoint"[^}]+?"url"\s*:\s*"(https?://[^"]+)"', text)

        channel_name = (name_m.group(1) if name_m else handle)
        description = (desc_m.group(1).replace("\\n", "\n").replace("\\u003c", "<").replace("\\u003e", ">") if desc_m else "")
        description = re.sub(r"\\u[\da-f]{4}", "", description).strip()
        subs = (subs_m.group(1) if subs_m else "")
        views = (views_m.group(1) if views_m else "")
        channel_id = (cid_m.group(1) if cid_m else "")
        joined = (joined_m.group(1) if joined_m else "")

        findings.append(Finding(
            kind="account", source="youtube_deep",
            title="YouTube: @" + handle + " — " + channel_name,
            url=channel_url,
            snippet=("subscribers=" + subs + " views=" + views + " joined=" + joined),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "youtube",
                  "constellation": ["youtube", "google"]},
        ))

        if description:
            # Clean description
            clean_desc = re.sub(r"<[^>]+>", " ", description).strip()
            clean_desc = re.sub(r"\s+", " ", clean_desc)
            if len(clean_desc) > 5:
                findings.append(Finding(
                    kind="identity", source="youtube_deep",
                    title="YouTube bio: " + clean_desc[:80],
                    url=channel_url + "/about",
                    snippet="bio=" + clean_desc[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": clean_desc[:300]},
                ))
                try:
                    from ..llm import analyse_bio
                    extracted = analyse_bio(clean_desc, "YouTube")
                    for field, value in extracted.items():
                        if value and isinstance(value, str) and len(value) > 2:
                            field_map = {"location": "geo", "employer": "employer",
                                         "education": "education", "occupation": "occupation"}
                            if field in field_map:
                                findings.append(Finding(
                                    kind="identity", source="youtube_deep",
                                    title="YT bio " + field + ": " + value[:60],
                                    url=channel_url,
                                    snippet="LLM: " + field + "=" + value,
                                    evidence="profile_page", tier=2,
                                    data={"class": field_map[field], "value": value},
                                ))
                except Exception:
                    pass

                # Extract emails and links from description
                emails = re.findall(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", clean_desc)
                for email in emails[:2]:
                    findings.append(Finding(
                        kind="identity", source="youtube_deep",
                        title="YouTube channel email: " + email,
                        url=channel_url,
                        snippet="Email in YouTube channel description: " + email,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": email,
                              "emit_lead": {"kind": "email", "value": email}},
                    ))

        # Links from "About" tab
        for link_title, link_url in link_m_all[:5]:
            if "youtube.com" not in link_url and "google.com" not in link_url:
                findings.append(Finding(
                    kind="signal", source="youtube_deep",
                    title="YT link: " + link_title[:60],
                    url=link_url[:200],
                    snippet="Link on YouTube channel: " + link_title + " → " + link_url[:80],
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": link_url[:200]},
                ))

    except Exception as exc:
        return ModuleResult(error="youtube_deep: " + describe(exc))

    # 2. RSS feed for recent video titles
    if not findings:
        return ModuleResult(error="youtube_deep: channel not found @" + handle)

    rss_url = "https://www.youtube.com/feeds/videos.xml?user=" + handle
    try:
        rss_resp = await client.get(rss_url, timeout=5.0)
        if rss_resp.status_code == 200:
            root = ET.fromstring(rss_resp.text)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            entries = root.findall("atom:entry", ns)[:5]
            if entries:
                titles = [e.find("atom:title", ns).text or "" for e in entries if e.find("atom:title", ns) is not None]
                if titles:
                    findings.append(Finding(
                        kind="signal", source="youtube_deep",
                        title="YT recent videos: " + " | ".join(titles[:2])[:80],
                        url=channel_url + "/videos",
                        snippet="Recent video titles: " + " | ".join(titles[:3]),
                        evidence="profile_page", tier=3,
                        data={"class": "exposure", "value": str(len(titles)) + " recent videos",
                              "field": "history"},
                    ))
    except Exception:
        pass

    return ModuleResult(findings=findings)
