"""Medium / Ghost / Substack — writer identity OSINT.

Medium has a semi-public API and HTML profiles:
  - @username → profile page (name, bio, followers, following)
  - RSS feed: medium.com/feed/@username → article titles, descriptions
  - JSON response from medium.com/@username?format=json

Ghost CMS instances expose RSS feeds and author pages.
Writers often include real name, location, employer in their bios.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def medium_profile(client: Client, seed: str) -> ModuleResult:
    """Medium writer profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="medium_profile: no handle")

    findings: list[Finding] = []
    profile_url = "https://medium.com/@" + handle

    # 1. Medium JSON endpoint (undocumented but public)
    try:
        json_data = await client.get_json(
            "https://medium.com/@" + handle,
            params={"format": "json"},
            headers={"Accept": "application/json"},
            timeout=5.0,
        )
        # Medium JSON has a prefix to prevent XSSI
        if isinstance(json_data, dict):
            payload = json_data.get("payload") or {}
            user_ref = payload.get("user") or payload.get("userMeta") or {}
            if not user_ref:
                # Sometimes nested under "value"
                user_ref = payload.get("value") or {}

            name = user_ref.get("name") or ""
            username = user_ref.get("username") or handle
            bio = user_ref.get("bio") or ""
            twitter = user_ref.get("twitterScreenName") or ""
            followers = user_ref.get("socialStats", {}).get("followerCount") or 0
            following = user_ref.get("socialStats", {}).get("followingCount") or 0

            if name:
                findings.append(Finding(
                    kind="account", source="medium_profile",
                    title="Medium: " + name + " (@" + username + ")",
                    url=profile_url,
                    snippet="followers=" + str(followers) + " bio=" + bio[:60],
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "medium"},
                ))
                if name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="medium_profile",
                        title="Medium name: " + name,
                        url=profile_url,
                        snippet="Medium real name=" + name,
                        evidence="profile_page", tier=2,
                        data={"class": "name", "value": name},
                    ))
                if bio:
                    findings.append(Finding(
                        kind="identity", source="medium_profile",
                        title="Medium bio: " + bio[:80],
                        url=profile_url,
                        snippet="bio=" + bio[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "bio", "value": bio[:300]},
                    ))
                if twitter:
                    findings.append(Finding(
                        kind="signal", source="medium_profile",
                        title="Medium → Twitter: @" + twitter,
                        url="https://twitter.com/" + twitter,
                        snippet="Medium links to Twitter: @" + twitter,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "twitter", "value": twitter},
                    ))
    except Exception:
        pass

    # 2. RSS feed — article titles and descriptions
    try:
        rss_text = await client.get_text(
            "https://medium.com/feed/@" + handle,
            timeout=5.0,
        )
        if rss_text and "<rss" in rss_text:
            # Extract article titles
            titles = re.findall(r"<title><!\[CDATA\[(.+?)\]\]></title>", rss_text)
            # First title is channel name
            if len(titles) > 1:
                article_titles = titles[1:6]
                # Infer tech topics from titles
                findings.append(Finding(
                    kind="signal", source="medium_profile",
                    title="Medium articles: " + (" | ".join(article_titles[:2]))[:70],
                    url="https://medium.com/@" + handle,
                    snippet="Recent titles: " + " | ".join(article_titles[:3]),
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": str(len(article_titles)) + " Medium articles",
                          "field": "tech_stack"},
                ))

            # Channel description often has real name/company
            desc_m = re.search(r"<description><!\[CDATA\[(.{10,200}?)\]\]></description>",
                                rss_text, re.DOTALL)
            if desc_m and not findings:  # only if JSON failed
                desc = desc_m.group(1).strip()
                findings.append(Finding(
                    kind="account", source="medium_profile",
                    title="Medium feed: " + desc[:60],
                    url=profile_url,
                    snippet="Medium RSS description: " + desc[:150],
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "medium"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="medium_profile: no data for @" + handle)
    return ModuleResult(findings=findings)
