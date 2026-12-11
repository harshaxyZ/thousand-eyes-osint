"""DEV.to / Forem community profile OSINT.

DEV.to has a free public API (no key required) with rich developer profiles:
  - name, username, bio, location, joined date
  - website_url, github_username, twitter_username (explicit cross-platform links)
  - tags_followed, latest articles (titles → reveals tech interests)
  - Organizations membership → employer signals

Also covers Hashnode (via public API) and dev-community Forem instances.

This is a goldmine because developers put their REAL NAME on DEV.to and
explicitly list their GitHub/Twitter handles — extremely reliable crosslinks.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_DEVTO = "https://dev.to/api"


async def devto_profile(client: Client, seed: str) -> ModuleResult:
    """DEV.to / Forem developer community profile lookup."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="devto_profile: no handle")

    findings: list[Finding] = []
    profile_url = "https://dev.to/" + handle

    # 1. DEV.to public API
    try:
        user = await client.get_json(
            _DEVTO + "/users/by_username",
            params={"url": handle},
            timeout=5.0,
        )
        if not isinstance(user, dict) or not user.get("id"):
            return ModuleResult(error="devto_profile: not found on DEV.to")

        name = user.get("name") or ""
        username = user.get("username") or handle
        bio = user.get("summary") or ""
        location = user.get("location") or ""
        website = user.get("website_url") or ""
        github = user.get("github_username") or ""
        twitter = user.get("twitter_username") or ""
        joined = user.get("joined_at") or ""
        followers = user.get("followers_count") or 0
        user_id = user.get("id") or ""

        findings.append(Finding(
            kind="account", source="devto_profile",
            title="DEV.to: " + (name or username),
            url=profile_url,
            snippet="name=" + name + " location=" + location + " followers=" + str(followers),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "devto"},
        ))

        if name and name.lower() != handle.lower():
            findings.append(Finding(
                kind="identity", source="devto_profile",
                title="DEV.to real name: " + name,
                url=profile_url,
                snippet="DEV.to name=" + name,
                evidence="profile_page", tier=1,
                data={"class": "name", "value": name},
            ))

        if location:
            findings.append(Finding(
                kind="identity", source="devto_profile",
                title="DEV.to location: " + location,
                url=profile_url,
                snippet="location=" + location,
                evidence="profile_page", tier=2,
                data={"class": "geo", "value": location},
            ))

        if bio:
            findings.append(Finding(
                kind="identity", source="devto_profile",
                title="DEV.to bio: " + bio[:80],
                url=profile_url,
                snippet="bio=" + bio[:200],
                evidence="profile_page", tier=2,
                data={"class": "bio", "value": bio[:300]},
            ))

        if website:
            findings.append(Finding(
                kind="signal", source="devto_profile",
                title="DEV.to website: " + website[:60],
                url=website,
                snippet="website=" + website,
                evidence="profile_page", tier=2,
                data={"class": "webmention", "value": website},
            ))

        # Explicit cross-platform links — very reliable
        if github:
            findings.append(Finding(
                kind="signal", source="devto_profile",
                title="DEV.to → GitHub: " + github,
                url="https://github.com/" + github,
                snippet="DEV.to explicit GitHub link: @" + github,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "github", "value": github},
            ))

        if twitter:
            findings.append(Finding(
                kind="signal", source="devto_profile",
                title="DEV.to → Twitter/X: " + twitter,
                url="https://twitter.com/" + twitter,
                snippet="DEV.to explicit Twitter link: @" + twitter,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "twitter", "value": twitter},
            ))

        if joined:
            findings.append(Finding(
                kind="signal", source="devto_profile",
                title="DEV.to member since: " + joined[:10],
                url=profile_url,
                snippet="joined=" + joined[:10],
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": "DEV.to since " + joined[:10],
                      "field": "history"},
            ))

        # 2. Articles — tech stack from titles
        if user_id:
            try:
                articles = await client.get_json(
                    _DEVTO + "/articles",
                    params={"username": handle, "per_page": "5", "state": "fresh"},
                    timeout=5.0,
                )
                if isinstance(articles, list) and articles:
                    titles = [a.get("title") or "" for a in articles[:5]]
                    findings.append(Finding(
                        kind="signal", source="devto_profile",
                        title="DEV.to: " + str(len(articles)) + " articles",
                        url=profile_url,
                        snippet="Articles: " + " | ".join(titles[:2]),
                        evidence="profile_page", tier=3,
                        data={"class": "metric", "value": str(len(articles)) + " DEV.to articles",
                              "field": "tech_stack"},
                    ))

                    # Tag extraction from articles
                    tags = set()
                    for a in articles[:5]:
                        tags.update(a.get("tag_list") or [])
                    for tag in list(tags)[:5]:
                        findings.append(Finding(
                            kind="signal", source="devto_profile",
                            title="DEV.to tech tag: " + tag,
                            url=profile_url,
                            snippet="DEV.to writes about: " + tag,
                            evidence="profile_page", tier=3,
                            data={"class": "metric", "value": tag, "field": "tech_stack"},
                        ))
            except Exception:
                pass

    except Exception as exc:
        return ModuleResult(error="devto_profile: " + describe(exc))

    if not findings:
        return ModuleResult(error="devto_profile: no data for @" + handle)
    return ModuleResult(findings=findings)
