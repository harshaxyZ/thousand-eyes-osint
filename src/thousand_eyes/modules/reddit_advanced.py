"""Reddit advanced profile OSINT — beyond basic account check.

Reddit's public JSON API (no key needed) gives:
  1. User overview: karma breakdown, account age, trophy list
  2. Comments + submissions: last 25 items → content analysis
     - Location mentions ("I'm from X", "in [city]")
     - Employer mentions ("at my company X", "my job at X")
     - Self-disclosures in /r/personalfinance, /r/relationships, etc.
  3. Subreddits they're active in → interests + location clues
  4. Awards received (popularity signal)
  5. Post/comment history from controversial/visible subreddits
  6. Saved data: Reddit profile → linked accounts via bio/flair

This arm processes public content to extract identity signals
without submitting any forms or logging in.
"""
from __future__ import annotations

import re
from collections import Counter

from ..http import Client, describe
from ..models import Finding, ModuleResult

_REDDIT = "https://www.reddit.com"


async def reddit_advanced(client: Client, seed: str) -> ModuleResult:
    """Reddit advanced profile: subreddits, location/employer mentions in comments."""
    handle = seed.strip().lstrip("u/").lstrip("@")
    if not handle:
        return ModuleResult(skipped="reddit_advanced: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.reddit.com/user/" + handle

    headers = {
        "User-Agent": "OSINT-audit-selfcheck/1.0 (personal research)",
        "Accept": "application/json",
    }

    # 1. User info
    try:
        user_data = await client.get_json(
            _REDDIT + "/user/" + handle + "/about.json",
            headers=headers, timeout=5.0,
        )
        if not isinstance(user_data, dict) or not user_data.get("data"):
            return ModuleResult(error="reddit_advanced: user not found")

        data = user_data["data"]
        name = data.get("name") or handle
        created = data.get("created_utc") or 0
        karma_link = data.get("link_karma") or 0
        karma_comment = data.get("comment_karma") or 0
        is_gold = data.get("is_gold") or False
        bio = data.get("subreddit", {}).get("public_description") or ""
        icon = data.get("icon_img") or ""

        import datetime
        created_str = datetime.datetime.utcfromtimestamp(created).strftime("%Y-%m-%d") if created else ""

        findings.append(Finding(
            kind="account", source="reddit_advanced",
            title="Reddit: u/" + name + " (karma=" + str(karma_link + karma_comment) + ")",
            url=profile_url,
            snippet="link_karma=" + str(karma_link) + " comment_karma=" + str(karma_comment)
                    + " since=" + created_str,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "reddit"},
        ))

        if bio and len(bio) > 5:
            findings.append(Finding(
                kind="identity", source="reddit_advanced",
                title="Reddit bio: " + bio[:80],
                url=profile_url,
                snippet="bio=" + bio[:200],
                evidence="profile_page", tier=2,
                data={"class": "bio", "value": bio[:300]},
            ))

        if created_str:
            findings.append(Finding(
                kind="signal", source="reddit_advanced",
                title="Reddit member since: " + created_str,
                url=profile_url,
                snippet="Reddit account created=" + created_str,
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": "Reddit since " + created_str,
                      "field": "history"},
            ))
    except Exception as exc:
        return ModuleResult(error="reddit_advanced: " + describe(exc))

    # 2. Comment history — subreddit frequency + location/employer extraction
    try:
        comments_data = await client.get_json(
            _REDDIT + "/user/" + handle + "/comments.json",
            params={"limit": "25", "sort": "new"},
            headers=headers,
            timeout=5.0,
        )
        if isinstance(comments_data, dict):
            comments = (comments_data.get("data") or {}).get("children") or []
            subreddits = Counter()
            location_hints = []
            employer_hints = []

            for c in comments:
                cdata = c.get("data") or {}
                sub = cdata.get("subreddit") or ""
                body = cdata.get("body") or ""
                if sub:
                    subreddits[sub] += 1

                # Location self-disclosures (common Reddit patterns)
                for pat in [
                    r"I(?:'m| am) (?:from|in|based in|located in|living in)\s+([A-Z][A-Za-z,\s]{3,40}?)(?:\s*[\.\,\!]|$)",
                    r"(?:live|living|based)\s+in\s+([A-Z][A-Za-z,\s]{3,40}?)(?:\s*[\.\,\!]|$)",
                ]:
                    loc_m = re.search(pat, body, re.IGNORECASE)
                    if loc_m:
                        location_hints.append(loc_m.group(1).strip())

                # Employer self-disclosures
                for pat in [
                    r"(?:work(?:ing)?|work(?:s)?|employed)\s+at\s+([A-Z][A-Za-z0-9 &,\.]{2,40}?)(?:\s*[\.\,\!])",
                    r"my\s+(?:job|employer|company|workplace)\s+(?:is\s+)?([A-Z][A-Za-z0-9 &,\.]{2,40}?)(?:\s*[\.\,\!])",
                ]:
                    emp_m = re.search(pat, body, re.IGNORECASE)
                    if emp_m:
                        employer_hints.append(emp_m.group(1).strip())

            # Top subreddits
            top_subs = [(sub, count) for sub, count in subreddits.most_common(5)]
            if top_subs:
                top_str = ", ".join(r"/r/" + s for s, _ in top_subs[:5])
                findings.append(Finding(
                    kind="signal", source="reddit_advanced",
                    title="Reddit active in: " + top_str[:80],
                    url=profile_url + "/comments",
                    snippet="Most active subreddits: " + top_str,
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": top_str, "field": "tech_stack"},
                ))

            # Location self-disclosures (take most common)
            if location_hints:
                loc_counter = Counter(location_hints)
                top_loc = loc_counter.most_common(1)[0][0]
                findings.append(Finding(
                    kind="identity", source="reddit_advanced",
                    title="Reddit self-disclosed location: " + top_loc[:60],
                    url=profile_url + "/comments",
                    snippet="Location mentioned in Reddit comments: " + top_loc,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": top_loc},
                ))

            # Employer self-disclosures
            if employer_hints:
                emp_counter = Counter(employer_hints)
                top_emp = emp_counter.most_common(1)[0][0]
                findings.append(Finding(
                    kind="identity", source="reddit_advanced",
                    title="Reddit self-disclosed employer: " + top_emp[:60],
                    url=profile_url + "/comments",
                    snippet="Employer mentioned in Reddit comments: " + top_emp,
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": top_emp},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="reddit_advanced: no data for u/" + handle)
    return ModuleResult(findings=findings)
