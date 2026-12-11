"""Social graph — who the target follows and who follows them.

Hacker POV:
  - GitHub following list → find target's colleagues (pivot to company network)
  - GitHub followers → who watches them (fans, recruiters, stalkers)
  - Reddit post history → what subreddits they post in = real interests, location
    clues (city subreddits, job subreddits), and sometimes second identities
  - Reddit comments → vocabulary, writing style (fingerprinting), time zone
    (by posting hours), real-name mentions in posts

No auth needed. All public APIs. Rate-limit respectful.
"""

from __future__ import annotations

import asyncio
import re
from collections import Counter
from datetime import datetime, timezone

from ..http import Client, describe
from ..models import Finding, ModuleResult

_GH_HEADERS = {
    "Accept": "application/vnd.github.v3+json",
    "User-Agent": "thousand-eyes/1.0 osint-self-audit",
}
_REDDIT_HEADERS = {"User-Agent": "thousand-eyes/1.0 osint-self-audit"}


async def github_social_graph(client: Client, seed: str) -> ModuleResult:
    """GitHub followers/following list — reveals colleagues and professional network."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_social_graph: no handle")

    findings = []

    # Fetch following (who the target follows — high signal: likely colleagues/friends)
    try:
        following = await client.get_json(
            "https://api.github.com/users/" + handle + "/following?per_page=30",
            headers=_GH_HEADERS, timeout=10.0,
        )
        if isinstance(following, list) and following:
            handles = [u.get("login", "") for u in following if u.get("login")][:20]
            if handles:
                findings.append(Finding(
                    kind="signal", source="github_social_graph",
                    title="GitHub follows: " + ", ".join(handles[:10]),
                    url="https://github.com/" + handle + "?tab=following",
                    snippet="following " + str(len(handles)) + " users: " + ", ".join(handles[:10]),
                    tier=2, data={"class": "metric",
                                  "value": "github following: " + ", ".join(handles)}
                ))
    except Exception:
        pass

    # Fetch followers (who follows them — network size, prominent connections)
    try:
        followers = await client.get_json(
            "https://api.github.com/users/" + handle + "/followers?per_page=30",
            headers=_GH_HEADERS, timeout=10.0,
        )
        if isinstance(followers, list) and followers:
            count = len(followers)
            notable = [u.get("login", "") for u in followers if u.get("login")][:5]
            findings.append(Finding(
                kind="signal", source="github_social_graph",
                title="GitHub followers: " + str(count) + "+ users",
                url="https://github.com/" + handle + "?tab=followers",
                snippet="followers sample: " + ", ".join(notable),
                tier=3, data={"class": "metric"}
            ))
    except Exception:
        pass

    return ModuleResult(findings=findings)


async def reddit_activity(client: Client, seed: str) -> ModuleResult:
    """Reddit post/comment history — subreddit activity reveals real interests and location.

    Hacker use:
    - City subreddits → approximate location
    - Job subreddits (r/cscareerquestions with 'my company' posts) → employer
    - r/relationship_advice posts → personal situation, real name in replies
    - Posting time pattern → time zone → narrowed location
    - Vocabulary and writing style → identity fingerprint
    """
    handle = seed.strip().lstrip("u/").lstrip("@")
    if not handle or len(handle) < 3:
        return ModuleResult(skipped="reddit_activity: no handle")

    # Fetch last 100 comments (reveals subreddit activity)
    url = "https://www.reddit.com/user/" + handle + "/comments.json?limit=100&raw_json=1"
    try:
        data = await client.get_json(url, headers=_REDDIT_HEADERS, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="reddit_activity: " + describe(exc))

    if not data or "error" in data:
        return ModuleResult()

    items = (data.get("data") or {}).get("children") or []
    if not items:
        return ModuleResult()

    findings = []
    subreddit_counter: Counter = Counter()
    hours: list[int] = []
    name_mentions: list[str] = []

    for item in items:
        d = (item.get("data") or {})
        sub = d.get("subreddit", "")
        if sub:
            subreddit_counter[sub] += 1
        created = d.get("created_utc")
        if created:
            try:
                dt = datetime.fromtimestamp(float(created), tz=timezone.utc)
                hours.append(dt.hour)
            except Exception:
                pass
        # Look for real name mentions in post body
        body = d.get("body", "")
        # Pattern: "I'm [Name]" / "My name is [Name]" etc.
        for m in re.finditer(r"\bI(?:'m| am)\s+([A-Z][a-z]{2,15})\b", body):
            name = m.group(1)
            if name not in ("The", "Not", "Just", "Here", "Sure", "Still", "Also"):
                name_mentions.append(name)

    # Top subreddits → reveals interests, possible location
    top_subs = subreddit_counter.most_common(10)
    if top_subs:
        sub_str = ", ".join("r/" + s + "(" + str(c) + ")" for s, c in top_subs[:7])
        findings.append(Finding(
            kind="signal", source="reddit_activity",
            title="Reddit active subreddits: " + sub_str[:120],
            url="https://www.reddit.com/user/" + handle,
            snippet="top subreddits by comment count: " + sub_str,
            tier=2, data={"class": "record",
                          "value": "reddit active in: " + sub_str}
        ))

    # Time zone inference from posting hours
    if len(hours) >= 10:
        # Peak hours
        hour_counts = Counter(hours)
        peak_hours = [h for h, _ in hour_counts.most_common(3)]
        # If peak is 2-8 UTC = US East, 9-17 UTC = Europe/India, etc.
        avg_peak = sum(peak_hours) / len(peak_hours)
        if 8 <= avg_peak <= 17:
            tz_guess = "UTC+5 to UTC+9 range (India/Asia)"
        elif 0 <= avg_peak < 8:
            tz_guess = "UTC-5 to UTC+1 range (Americas/Europe)"
        else:
            tz_guess = "UTC+8 to UTC+12 range (East Asia/Pacific)"
        findings.append(Finding(
            kind="signal", source="reddit_activity",
            title="Reddit posting time zone (inferred): " + tz_guess,
            url="https://www.reddit.com/user/" + handle,
            snippet="peak posting hours (UTC): " + str(sorted(peak_hours)) + " → " + tz_guess,
            tier=3, data={"class": "geo", "value": tz_guess}
        ))

    # Location subreddits
    location_subs = {s for s, _ in top_subs
                     if any(kw in s.lower() for kw in
                            ("bangalore", "mumbai", "delhi", "india",
                             "london", "nyc", "newyork", "losangeles",
                             "canada", "australia", "singapore", "dubai"))}
    for loc_sub in location_subs:
        findings.append(Finding(
            kind="signal", source="reddit_activity",
            title="Reddit location clue: r/" + loc_sub,
            url="https://www.reddit.com/r/" + loc_sub,
            snippet="active in location-specific subreddit r/" + loc_sub,
            tier=2, data={"class": "geo", "value": loc_sub}
        ))

    # Name mentions
    if name_mentions:
        name_counter = Counter(name_mentions)
        top_name = name_counter.most_common(1)[0][0]
        if name_counter[top_name] >= 2:
            findings.append(Finding(
                kind="identity", source="reddit_activity",
                title="Reddit self-identifies as: " + top_name,
                url="https://www.reddit.com/user/" + handle,
                snippet='self-identified as "' + top_name + '" in ' +
                        str(name_counter[top_name]) + " comments",
                evidence="body_named", tier=2,
                data={"class": "name", "value": top_name}
            ))

    return ModuleResult(findings=findings)
