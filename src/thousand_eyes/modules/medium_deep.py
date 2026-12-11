"""Medium deep OSINT — articles, topics, bio from Medium public profile.

Medium exposes:
  - Public profile: display name, bio, follower count, topic interests
  - Articles: titles, publication dates, reading time, clap count
  - Publications authored (organization membership)
  - Twitter/social links in bio

Using Medium's public API (keyless, rate limited):
  https://medium.com/@handle?format=json
  https://api.medium.com/v1/users/{id}  (requires OAuth — skipped)
  https://medium.com/@handle/latest (RSS fallback)
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def medium_deep(client: Client, seed: str) -> ModuleResult:
    """Deep Medium OSINT: profile, articles, topic interests."""
    handle = seed.strip().lstrip("@").split("?")[0].split("/")[0]
    if not handle:
        return ModuleResult(skipped="medium_deep: no handle")

    findings: list[Finding] = []
    profile_url = "https://medium.com/@" + handle

    # 1. Profile via JSON endpoint (undocumented but public)
    try:
        resp = await client.get(
            profile_url,
            params={"format": "json"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=8.0,
        )
        if resp.status_code == 200:
            text = resp.text
            # Medium JSON is prefixed with ])}while(1);</x> to prevent CSRF
            if text.startswith("])}while(1);</x>"):
                text = text[16:]
            import json
            try:
                data = json.loads(text)
                payload = data.get("payload") or {}
                user = payload.get("user") or {}
                if user:
                    name = user.get("name") or ""
                    bio = user.get("bio") or ""
                    image_url = user.get("imageUrl") or ""
                    twitter = user.get("twitterScreenName") or ""
                    follower_count = user.get("socialStats", {}).get("followerCount", 0)

                    # Main account finding
                    findings.append(Finding(
                        kind="account", source="medium_deep",
                        title="Medium: @" + handle + (" — " + name if name else ""),
                        url=profile_url,
                        snippet=("followers=" + str(follower_count)
                                 + (" | " + bio[:60] if bio else "")),
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "medium",
                              "constellation": ["medium"]},
                    ))

                    if name:
                        findings.append(Finding(
                            kind="identity", source="medium_deep",
                            title="Medium display name: " + name,
                            url=profile_url,
                            snippet="Medium name=" + name,
                            evidence="profile_page", tier=2,
                            data={"class": "name", "value": name},
                        ))

                    if bio and len(bio) > 5:
                        findings.append(Finding(
                            kind="identity", source="medium_deep",
                            title="Medium bio",
                            url=profile_url,
                            snippet="bio=" + bio[:160],
                            evidence="profile_page", tier=2,
                            data={"class": "bio", "value": bio[:300]},
                        ))
                        # LLM bio analysis
                        try:
                            from ..llm import analyse_bio
                            extracted = analyse_bio(bio, "Medium")
                            for field, value in extracted.items():
                                if field == "tech_stack" and isinstance(value, list):
                                    for tech in value[:3]:
                                        if tech:
                                            findings.append(Finding(
                                                kind="signal", source="medium_deep",
                                                title="Medium bio tech: " + str(tech),
                                                url=profile_url,
                                                snippet="LLM extracted: " + str(tech),
                                                evidence="profile_page", tier=3,
                                                data={"class": "metric", "value": str(tech),
                                                      "field": "tech_stack"},
                                            ))
                                elif value and isinstance(value, str) and len(value) > 2:
                                    field_map = {"location": "geo", "occupation": "occupation",
                                                 "employer": "employer", "education": "education"}
                                    mapped = field_map.get(field, "")
                                    if mapped:
                                        findings.append(Finding(
                                            kind="identity", source="medium_deep",
                                            title="Medium bio " + field + ": " + value[:60],
                                            url=profile_url,
                                            snippet="LLM: " + field + "=" + value,
                                            evidence="profile_page", tier=2,
                                            data={"class": field_map.get(field, "record"),
                                                  "value": value},
                                        ))
                        except Exception:
                            pass

                    if twitter:
                        findings.append(Finding(
                            kind="signal", source="medium_deep",
                            title="Medium → Twitter: @" + twitter,
                            url="https://twitter.com/" + twitter,
                            snippet="Medium profile links Twitter: @" + twitter,
                            evidence="profile_page", tier=2,
                            data={"class": "account", "platform": "twitter",
                                  "constellation": ["medium", "twitter"]},
                        ))

                    # Articles from payload
                    posts = payload.get("userMeta", {}).get("numberOfPostsPublished", 0)
                    if posts:
                        findings.append(Finding(
                            kind="signal", source="medium_deep",
                            title="Medium articles: " + str(posts) + " published",
                            url=profile_url + "/latest",
                            snippet="Total Medium articles: " + str(posts),
                            evidence="profile_page", tier=3,
                            data={"class": "metric", "value": "Articles: " + str(posts),
                                  "field": "history"},
                        ))
            except (json.JSONDecodeError, KeyError):
                pass
    except Exception:
        pass

    # 2. RSS feed fallback — get recent article titles
    if not findings:
        try:
            rss_resp = await client.get(
                "https://medium.com/feed/@" + handle,
                timeout=6.0,
            )
            if rss_resp.status_code == 200:
                rss_text = rss_resp.text
                try:
                    root = ET.fromstring(rss_text)
                    ns = {"atom": "http://www.w3.org/2005/Atom"}
                    channel = root.find("channel")
                    if channel is not None:
                        # Author info
                        title_el = channel.find("title")
                        if title_el is not None and title_el.text:
                            findings.append(Finding(
                                kind="account", source="medium_deep",
                                title="Medium: " + title_el.text[:80],
                                url=profile_url,
                                snippet="RSS feed confirmed: " + title_el.text[:80],
                                evidence="profile_page", tier=2,
                                data={"class": "account", "platform": "medium"},
                            ))
                        # Recent articles
                        items = channel.findall("item")[:5]
                        for item in items:
                            title_el = item.find("title")
                            link_el = item.find("link")
                            if title_el is not None and link_el is not None:
                                findings.append(Finding(
                                    kind="signal", source="medium_deep",
                                    title="Medium article: " + (title_el.text or "")[:80],
                                    url=link_el.text or profile_url,
                                    snippet="Medium article by @" + handle,
                                    evidence="profile_page", tier=3,
                                    data={"class": "exposure", "value": link_el.text or "",
                                          "field": "history"},
                                ))
                except ET.ParseError:
                    pass
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="medium_deep: no data found for @" + handle)
    return ModuleResult(findings=findings)
