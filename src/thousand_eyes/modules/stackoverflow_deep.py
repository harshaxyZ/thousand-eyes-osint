"""Stack Overflow deep OSINT — tech stack from answers, employer from profile.

Stack Overflow exposes a full public API (no key required) with:
  - User profile: location, website, employer (from "About me"), reputation
  - Tags answered: exact technology expertise with answer counts
  - Linked accounts: GitHub, Twitter, etc. in the profile
  - About me text: free-text bio for LLM analysis

This arm runs on handle seeds. It first searches SO for the handle,
then fetches the profile and answers.

API: api.stackexchange.com (keyless, 300 requests/day unauth)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_API = "https://api.stackexchange.com/2.3"
_SITE = "stackoverflow"


async def stackoverflow_deep(client: Client, seed: str) -> ModuleResult:
    """Deep Stack Overflow OSINT: profile + tech tags."""
    handle = seed.strip().lstrip("@").split("?")[0].split("/")[0]
    if not handle:
        return ModuleResult(skipped="stackoverflow_deep: no handle")

    findings: list[Finding] = []

    # 1. Search for user by name
    try:
        search_data = await client.get_json(
            _API + "/users",
            params={"inname": handle, "site": _SITE, "pagesize": "5",
                    "order": "desc", "sort": "reputation"},
            timeout=8.0,
        )
    except Exception as exc:
        return ModuleResult(error="stackoverflow_deep: " + describe(exc))

    if not search_data:
        return ModuleResult(error="stackoverflow_deep: no response")

    items = (search_data or {}).get("items") or []
    if not items:
        return ModuleResult()

    # Find the best matching user
    user = None
    for item in items[:3]:
        display = (item.get("display_name") or "").lower()
        if handle.lower() in display or display in handle.lower():
            user = item
            break
    if not user:
        user = items[0]

    user_id = user.get("user_id")
    display_name = user.get("display_name") or handle
    profile_url = user.get("link") or ("https://stackoverflow.com/users/" + str(user_id))
    reputation = user.get("reputation") or 0
    location = user.get("location") or ""

    # 2. Main account finding
    findings.append(Finding(
        kind="account", source="stackoverflow_deep",
        title="Stack Overflow: " + display_name,
        url=profile_url,
        snippet=("reputation=" + str(reputation) + (" | " + location if location else "")),
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "stackoverflow",
              "constellation": ["stackoverflow"]},
    ))

    # Location
    if location:
        findings.append(Finding(
            kind="identity", source="stackoverflow_deep",
            title="SO location: " + location,
            url=profile_url,
            snippet="Stack Overflow location field: " + location,
            evidence="profile_page", tier=2,
            data={"class": "geo", "value": location},
        ))

    # Website URL from profile
    website = user.get("website_url") or ""
    if website:
        findings.append(Finding(
            kind="identity", source="stackoverflow_deep",
            title="SO website: " + website,
            url=profile_url,
            snippet="Stack Overflow profile website: " + website,
            evidence="profile_page", tier=2,
            data={"class": "webmention", "value": website},
        ))

    if not user_id:
        return ModuleResult(findings=findings)

    # 3. Top tags (technologies this user has answered questions about)
    try:
        tags_data = await client.get_json(
            _API + "/users/" + str(user_id) + "/tags",
            params={"site": _SITE, "pagesize": "20", "order": "desc", "sort": "popular"},
            timeout=6.0,
        )
        tag_items = (tags_data or {}).get("items") or []
        if tag_items:
            top_tags = [t.get("name") for t in tag_items[:10] if t.get("name")]
            if top_tags:
                findings.append(Finding(
                    kind="signal", source="stackoverflow_deep",
                    title="SO tech stack: " + ", ".join(top_tags[:8]),
                    url=profile_url + "?tab=tags",
                    snippet="Top answer tags: " + ", ".join(top_tags[:10]),
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "SO tech: " + ", ".join(top_tags[:8]),
                          "field": "tech_stack"},
                ))
                # Add each top tech as individual tech_stack finding
                for tag in top_tags[:5]:
                    findings.append(Finding(
                        kind="signal", source="stackoverflow_deep",
                        title="Tech expertise: " + tag,
                        url="https://stackoverflow.com/questions/tagged/" + tag,
                        snippet="SO answer tag with high count",
                        evidence="profile_page", tier=3,
                        data={"class": "metric", "value": tag, "field": "tech_stack"},
                    ))
    except Exception:
        pass

    # 4. About me text from full profile
    try:
        full_data = await client.get_json(
            _API + "/users/" + str(user_id),
            params={"site": _SITE, "filter": "withbody"},
            timeout=6.0,
        )
        full_items = (full_data or {}).get("items") or []
        if full_items:
            about_me_html = full_items[0].get("about_me") or ""
            # Strip HTML tags
            about_me = re.sub(r"<[^>]+>", " ", about_me_html).strip()
            about_me = re.sub(r"\s+", " ", about_me)
            if about_me and len(about_me) > 20:
                findings.append(Finding(
                    kind="identity", source="stackoverflow_deep",
                    title="SO about me",
                    url=profile_url,
                    snippet="about_me=" + about_me[:160],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": about_me[:300]},
                ))
                # LLM bio analysis
                try:
                    from ..llm import analyse_bio
                    extracted = analyse_bio(about_me, "Stack Overflow")
                    for field, value in extracted.items():
                        if field == "tech_stack" and isinstance(value, list):
                            for tech in value[:5]:
                                if tech:
                                    findings.append(Finding(
                                        kind="signal", source="stackoverflow_deep",
                                        title="SO bio tech: " + str(tech),
                                        url=profile_url,
                                        snippet="LLM extracted tech from SO bio: " + str(tech),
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
                                    kind="identity", source="stackoverflow_deep",
                                    title="SO bio " + field + ": " + value[:60],
                                    url=profile_url,
                                    snippet="LLM extracted from SO bio: " + field + "=" + value,
                                    evidence="profile_page", tier=2,
                                    data={"class": field_map.get(field, "record"),
                                          "value": value},
                                ))
                except Exception:
                    pass
    except Exception:
        pass

    return ModuleResult(findings=findings)
