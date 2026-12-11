"""Stack Overflow / Stack Exchange deep profile OSINT.

Stack Exchange has a public API v2.3 (keyless with 300 req/day):
  - User search by name/handle
  - Full profile: display_name, real_name, location, website_url, about_me,
    reputation, badge counts, top tags (reveals tech expertise)
  - Associated accounts across ALL 180+ Stack Exchange sites:
    ServerFault → sysadmin, Security.SE → security researcher,
    AskUbuntu → Linux user, MathSE → mathematician, etc.
  - Top answers → reveals expertise areas

This is extremely high value for technical profiles:
  - Reputation is public proof of technical depth
  - Associated accounts link to 180+ SE communities
  - about_me often has real email, LinkedIn, website
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_SE = "https://api.stackexchange.com/2.3"


async def stackoverflow_deep(client: Client, seed: str) -> ModuleResult:
    """Deep Stack Exchange profile OSINT across all sites."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="stackoverflow_deep: no handle")

    findings: list[Finding] = []

    # 1. Search for user by display_name on Stack Overflow
    try:
        search_data = await client.get_json(
            _SE + "/users",
            params={
                "inname": handle,
                "site": "stackoverflow",
                "pagesize": "3",
                "order": "desc",
                "sort": "reputation",
                "filter": "!9_bDE(fI5",  # include about_me, website_url
            },
            timeout=5.0,
        )
        if not isinstance(search_data, dict):
            return ModuleResult(error="stackoverflow_deep: API error")

        items = search_data.get("items") or []
        # Find best match
        best = None
        for item in items:
            if item.get("display_name", "").lower() == handle.lower():
                best = item
                break
        if not best and items:
            # fuzzy: take highest reputation
            best = items[0]

        if not best:
            return ModuleResult(error="stackoverflow_deep: not found on Stack Overflow")

        user_id = best.get("user_id") or ""
        display_name = best.get("display_name") or ""
        location = best.get("location") or ""
        website = best.get("website_url") or ""
        about_me = best.get("about_me") or ""
        reputation = best.get("reputation") or 0
        created = best.get("creation_date") or 0
        profile_url = best.get("link") or ("https://stackoverflow.com/users/" + str(user_id))

        # Clean about_me HTML
        if about_me:
            about_clean = re.sub(r"<[^>]+>", " ", about_me)
            about_clean = re.sub(r"\s+", " ", about_clean).strip()
        else:
            about_clean = ""

        findings.append(Finding(
            kind="account", source="stackoverflow_deep",
            title="Stack Overflow: " + display_name + " (rep=" + str(reputation) + ")",
            url=profile_url,
            snippet="location=" + location + " rep=" + str(reputation),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "stackoverflow"},
        ))

        if display_name and display_name.lower() != handle.lower():
            findings.append(Finding(
                kind="identity", source="stackoverflow_deep",
                title="SO display name: " + display_name,
                url=profile_url,
                snippet="display_name=" + display_name,
                evidence="profile_page", tier=2,
                data={"class": "name", "value": display_name},
            ))

        if location:
            findings.append(Finding(
                kind="identity", source="stackoverflow_deep",
                title="SO location: " + location,
                url=profile_url,
                snippet="Stack Overflow location=" + location,
                evidence="profile_page", tier=2,
                data={"class": "geo", "value": location},
            ))

        if website:
            findings.append(Finding(
                kind="signal", source="stackoverflow_deep",
                title="SO website: " + website[:60],
                url=website,
                snippet="website=" + website,
                evidence="profile_page", tier=2,
                data={"class": "webmention", "value": website},
            ))

        if about_clean and len(about_clean) > 10:
            findings.append(Finding(
                kind="identity", source="stackoverflow_deep",
                title="SO about: " + about_clean[:80],
                url=profile_url,
                snippet="about_me=" + about_clean[:200],
                evidence="profile_page", tier=2,
                data={"class": "bio", "value": about_clean[:300]},
            ))
            # Extract emails from about_me
            for em in re.findall(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", about_clean):
                findings.append(Finding(
                    kind="identity", source="stackoverflow_deep",
                    title="Email in SO bio: " + em,
                    url=profile_url,
                    snippet="Email found in SO about_me: " + em,
                    evidence="profile_page", tier=1,
                    data={"class": "email", "value": em},
                    emit_lead={"kind": "email", "value": em},
                ))

        if reputation > 0:
            tier_rep = 1 if reputation >= 10000 else (2 if reputation >= 1000 else 3)
            findings.append(Finding(
                kind="signal", source="stackoverflow_deep",
                title="SO reputation: " + str(reputation),
                url=profile_url,
                snippet="Stack Overflow reputation=" + str(reputation),
                evidence="profile_page", tier=tier_rep,
                data={"class": "metric", "value": "SO rep " + str(reputation),
                      "field": "tech_stack"},
            ))

        # 2. Top tags (expertise)
        if user_id:
            try:
                tags_data = await client.get_json(
                    _SE + "/users/" + str(user_id) + "/top-answer-tags",
                    params={"site": "stackoverflow", "pagesize": "5"},
                    timeout=5.0,
                )
                if isinstance(tags_data, dict):
                    for tag_item in (tags_data.get("items") or [])[:5]:
                        tag = tag_item.get("tag_name") or ""
                        score = tag_item.get("answer_score") or 0
                        if tag:
                            findings.append(Finding(
                                kind="signal", source="stackoverflow_deep",
                                title="SO expertise: " + tag + " (score=" + str(score) + ")",
                                url=profile_url + "?tab=answers",
                                snippet="Top tag on SO: " + tag + " score=" + str(score),
                                evidence="profile_page", tier=2,
                                data={"class": "metric", "value": tag, "field": "tech_stack"},
                            ))
            except Exception:
                pass

            # 3. Associated accounts on other SE sites
            try:
                assoc_data = await client.get_json(
                    _SE + "/users/" + str(user_id) + "/associated",
                    params={"pagesize": "10"},
                    timeout=5.0,
                )
                if isinstance(assoc_data, dict):
                    se_sites = assoc_data.get("items") or []
                    high_rep = [(s.get("site_name", ""), s.get("reputation", 0))
                                for s in se_sites if (s.get("reputation") or 0) >= 100]
                    for site_name, rep in sorted(high_rep, key=lambda x: -x[1])[:5]:
                        findings.append(Finding(
                            kind="signal", source="stackoverflow_deep",
                            title="SE community: " + site_name + " (rep=" + str(rep) + ")",
                            url=profile_url,
                            snippet="Active on SE site: " + site_name + " rep=" + str(rep),
                            evidence="profile_page", tier=3,
                            data={"class": "metric", "value": site_name,
                                  "field": "tech_stack"},
                        ))
            except Exception:
                pass

    except Exception as exc:
        return ModuleResult(error="stackoverflow_deep: " + describe(exc))

    if not findings:
        return ModuleResult(error="stackoverflow_deep: no data for " + handle)
    return ModuleResult(findings=findings)
