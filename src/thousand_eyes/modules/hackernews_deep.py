"""HackerNews deep OSINT — comment karma, top submissions, tech expertise.

HackerNews has a public Algolia-powered API and direct Firebase API:
  - User profile: karma, about text, created date
  - Submitted stories: titles, URLs, scores, comments
  - Comment history: topics they discuss, expertise areas
  - About field: often contains real name, company, Twitter handle, website

Firebase API: https://hacker-news.firebaseio.com/v0/user/{id}.json
Algolia: https://hn.algolia.com/api/v1/search
"""
from __future__ import annotations

import re
from collections import Counter

from ..http import Client, describe
from ..models import Finding, ModuleResult

_FIREBASE = "https://hacker-news.firebaseio.com/v0"
_ALGOLIA = "https://hn.algolia.com/api/v1"


async def hackernews_deep(client: Client, seed: str) -> ModuleResult:
    """Deep HackerNews OSINT."""
    handle = seed.strip().lstrip("@").split("?")[0].split("/")[0]
    if not handle:
        return ModuleResult(skipped="hackernews_deep: no handle")

    findings: list[Finding] = []
    profile_url = "https://news.ycombinator.com/user?id=" + handle

    # 1. Firebase user API
    try:
        user_data = await client.get_json(
            _FIREBASE + "/user/" + handle + ".json",
            timeout=5.0,
        )
        if not user_data:
            return ModuleResult(error="hackernews_deep: user not found on HN")

        karma = user_data.get("karma") or 0
        created = user_data.get("created") or 0
        about = user_data.get("about") or ""
        submitted = user_data.get("submitted") or []

        # Main account
        findings.append(Finding(
            kind="account", source="hackernews_deep",
            title="HackerNews: " + handle,
            url=profile_url,
            snippet=("karma=" + str(karma) + " | posts=" + str(len(submitted))),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "hackernews",
                  "constellation": ["hackernews"]},
        ))

        # About field — rich source of identity
        if about:
            # Strip HTML
            about_clean = re.sub(r"<[^>]+>", " ", about).strip()
            about_clean = re.sub(r"\s+", " ", about_clean)
            if about_clean and len(about_clean) > 5:
                findings.append(Finding(
                    kind="identity", source="hackernews_deep",
                    title="HN about: " + about_clean[:80],
                    url=profile_url,
                    snippet="about=" + about_clean[:160],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": about_clean[:300]},
                ))

                # Extract links from about
                links = re.findall(r'href="([^"]+)"', about) + re.findall(r"https?://\S+", about_clean)
                for link in links[:3]:
                    link = link.strip().rstrip(".,)")
                    if link.startswith("http"):
                        findings.append(Finding(
                            kind="signal", source="hackernews_deep",
                            title="HN profile link: " + link[:80],
                            url=link,
                            snippet="Link in HN about field: " + link,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": link},
                        ))

                # LLM bio analysis
                try:
                    from ..llm import analyse_bio
                    extracted = analyse_bio(about_clean, "HackerNews")
                    for field, value in extracted.items():
                        if field == "tech_stack" and isinstance(value, list):
                            for tech in value[:3]:
                                if tech:
                                    findings.append(Finding(
                                        kind="signal", source="hackernews_deep",
                                        title="HN bio tech: " + str(tech),
                                        url=profile_url,
                                        snippet="LLM: " + str(tech),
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
                                    kind="identity", source="hackernews_deep",
                                    title="HN bio " + field + ": " + value[:60],
                                    url=profile_url,
                                    snippet="LLM: " + field + "=" + value,
                                    evidence="profile_page", tier=2,
                                    data={"class": field_map.get(field, "record"),
                                          "value": value},
                                ))
                except Exception:
                    pass

        # Karma tier
        if karma >= 10000:
            tier_label = "power user (10k+ karma)"
        elif karma >= 1000:
            tier_label = "active user (1k+ karma)"
        elif karma >= 100:
            tier_label = "regular user (100+ karma)"
        else:
            tier_label = "occasional user (<100 karma)"
        findings.append(Finding(
            kind="signal", source="hackernews_deep",
            title="HN karma: " + str(karma) + " (" + tier_label + ")",
            url=profile_url + "?tab=submitted",
            snippet="karma=" + str(karma) + " submitted=" + str(len(submitted)),
            evidence="profile_page", tier=3,
            data={"class": "metric", "value": "HN karma: " + str(karma), "field": "history"},
        ))

    except Exception as exc:
        return ModuleResult(error="hackernews_deep: " + describe(exc))

    # 2. Algolia search for top submissions
    try:
        search_data = await client.get_json(
            _ALGOLIA + "/search",
            params={"query": "", "tags": "story,author_" + handle,
                    "hitsPerPage": "5"},
            timeout=5.0,
        )
        hits = (search_data or {}).get("hits") or []
        if hits:
            domains: Counter = Counter()
            for hit in hits[:5]:
                url = hit.get("url") or ""
                title = hit.get("title") or ""
                score = hit.get("points") or 0
                if url and title:
                    # Extract domain
                    dm = re.search(r"https?://(?:www\.)?([^/]+)", url)
                    if dm:
                        domains[dm.group(1)] += 1
                    findings.append(Finding(
                        kind="signal", source="hackernews_deep",
                        title="HN post: " + str(title)[:80],
                        url="https://news.ycombinator.com/item?id=" + str(hit.get("objectID") or ""),
                        snippet="score=" + str(score) + " | " + url[:80],
                        evidence="profile_page", tier=3,
                        data={"class": "exposure", "value": url[:100], "field": "history"},
                    ))
            if domains:
                top_domain = domains.most_common(1)[0][0]
                findings.append(Finding(
                    kind="signal", source="hackernews_deep",
                    title="HN most shared domain: " + top_domain,
                    url="https://" + top_domain,
                    snippet="Most shared source on HN: " + top_domain,
                    evidence="profile_page", tier=3,
                    data={"class": "webmention", "value": top_domain},
                ))
    except Exception:
        pass

    return ModuleResult(findings=findings)
