"""Reddit social intelligence — post history, subreddit activity, timezone analysis.

Reddit is one of the most information-dense platforms for OSINT.
Everything here is public and keyless:

  1. Reddit user JSON (completely keyless!):
     GET https://www.reddit.com/user/{handle}/about.json
     Returns: name, created_utc, comment_karma, link_karma, is_gold, verified
     Created timestamp = exact account creation date!

  2. Reddit recent comments (most revealing):
     GET https://www.reddit.com/user/{handle}/comments.json?limit=25
     Returns: comment bodies, subreddits, timestamps
     → Location clues (mentions of city/state/country)
     → Employer clues (mentions of "my company", "where I work")
     → Interest clusters (which subreddits they frequent)
     → Personal facts (health conditions, relationships)

  3. Reddit recent posts:
     GET https://www.reddit.com/user/{handle}/submitted.json?limit=10
     Returns: post titles, subreddits, URLs, scores

  4. Timezone inference from post/comment times:
     Reddit stores exact UTC timestamps
     If someone posts consistently between 2am-4am UTC, they're likely in Asia
     If 7pm-11pm UTC, likely US East Coast

  5. Subreddit frequency analysis:
     What subreddits does the user frequent most?
     → r/chicago = likely Chicago resident
     → r/cscareerquestions = likely CS professional
     → r/personalfinance = interested in money
     → r/XXX = lifestyle indicators

  6. Username mentions in other posts:
     GET https://www.reddit.com/search.json?q=u/{handle}&sort=new
     Finds posts that mention the user

  7. Cross-posting habits:
     Posting same content to multiple subreddits = social media pattern

  8. Award analysis:
     Users who buy Reddit gold/awards reveal spending patterns

  9. Reddit profiles often link other accounts:
     GET https://www.reddit.com/user/{handle}/about.json
     "subreddit.user_is_banned" = false usually
     Check "subreddit.banner_img" for custom banner URLs

  10. Pushshift (Reddit archive):
      Deleted posts/comments preserved at:
      GET https://api.pushshift.io/reddit/comment/search?author={handle}
      Note: Often rate-limited

  11. Redditinvestigator.com:
      Provides karma analysis, most active subreddits
"""
from __future__ import annotations

import re
from collections import Counter

from ..http import Client
from ..models import Finding, ModuleResult


LOCATION_SUBREDDITS = {
    "nyc": "New York City", "chicago": "Chicago", "losangeles": "Los Angeles",
    "sanfrancisco": "San Francisco", "seattle": "Seattle", "boston": "Boston",
    "london": "London", "unitedkingdom": "United Kingdom", "australia": "Australia",
    "india": "India", "canada": "Canada", "germany": "Germany", "france": "France",
    "toronto": "Toronto", "bangalore": "Bangalore", "mumbai": "Mumbai",
    "singapore": "Singapore", "dubai": "Dubai", "amsterdam": "Amsterdam",
    "berlin": "Berlin", "paris": "Paris", "tokyo": "Tokyo",
}

PROFESSIONAL_SUBREDDITS = {
    "cscareerquestions": "Software Engineering Career",
    "learnprogramming": "Learning to Code",
    "webdev": "Web Development",
    "datascience": "Data Science",
    "machinelearning": "Machine Learning",
    "devops": "DevOps",
    "sysadmin": "System Administration",
    "networking": "Networking",
    "netsec": "Network Security",
    "cybersecurity": "Cybersecurity",
    "medicine": "Medicine",
    "law": "Law",
    "personalfinance": "Finance Professional",
    "investing": "Investment Professional",
    "startups": "Startup Founder/Employee",
    "entrepreneur": "Entrepreneur",
}


async def reddit_social_intel(client: Client, seed: str) -> ModuleResult:
    """Reddit social intel: account age, subreddit analysis, timezone inference."""
    handle = seed.strip().lstrip("u/").lstrip("/u/")
    if not handle:
        return ModuleResult(skipped="reddit_social_intel: no handle")

    findings: list[Finding] = []

    # 1. Reddit user about.json
    try:
        about_data = await client.get_json(
            "https://www.reddit.com/user/" + handle + "/about.json",
            headers={"User-Agent": "thousand-eyes-osint/1.0 (passive research)"},
        )
        if isinstance(about_data, dict):
            data = about_data.get("data") or {}
            if data:
                created_utc = data.get("created_utc") or 0
                total_karma = (data.get("comment_karma") or 0) + (data.get("link_karma") or 0)
                verified = data.get("verified") or False
                is_gold = data.get("is_gold") or False

                from datetime import datetime, timezone
                if created_utc:
                    created_dt = datetime.fromtimestamp(created_utc, tz=timezone.utc)
                    created_str = created_dt.strftime("%Y-%m-%d")
                else:
                    created_str = ""

                meta_parts = []
                if created_str:
                    meta_parts.append("joined " + created_str)
                if total_karma:
                    meta_parts.append(str(total_karma) + " karma")
                if verified:
                    meta_parts.append("email verified")
                if is_gold:
                    meta_parts.append("premium")

                findings.append(Finding(
                    kind="account", source="reddit_social_intel",
                    title="Reddit u/" + handle + " (" + ", ".join(meta_parts) + ")",
                    url="https://www.reddit.com/user/" + handle + "/",
                    snippet="Reddit: " + " ".join(meta_parts),
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "reddit"},
                ))
    except Exception:
        pass

    # 2. Comment analysis for location, profession, timezone
    try:
        comments_data = await client.get_json(
            "https://www.reddit.com/user/" + handle + "/comments.json",
            params={"limit": "15"},
            headers={"User-Agent": "thousand-eyes-osint/1.0 (passive research)"},
        )
        if isinstance(comments_data, dict):
            children = (comments_data.get("data") or {}).get("children") or []
            subreddits: list[str] = []
            post_hours: list[int] = []

            for child in children[:12]:
                item = child.get("data") or {}
                sub = (item.get("subreddit") or "").lower()
                if sub:
                    subreddits.append(sub)
                created = item.get("created_utc") or 0
                if created:
                    from datetime import datetime, timezone
                    dt = datetime.fromtimestamp(created, tz=timezone.utc)
                    post_hours.append(dt.hour)

            # Subreddit analysis
            if subreddits:
                sub_counts = Counter(subreddits)
                top_subs = [s for s, _ in sub_counts.most_common(5)]

                # Location hints
                location_hints = [LOCATION_SUBREDDITS[s] for s in top_subs if s in LOCATION_SUBREDDITS]
                if location_hints:
                    findings.append(Finding(
                        kind="signal", source="reddit_social_intel",
                        title="Reddit location hint: " + ", ".join(location_hints[:2]),
                        url="https://www.reddit.com/user/" + handle + "/",
                        snippet="Reddit: active in location-specific subs " + ", ".join(["r/" + s for s in top_subs if s in LOCATION_SUBREDDITS]),
                        evidence="profile_page", tier=2,
                        data={"class": "geo",
                              "value": "reddit_location=" + ", ".join(location_hints[:2])},
                    ))

                # Professional hints
                pro_hints = [PROFESSIONAL_SUBREDDITS[s] for s in top_subs if s in PROFESSIONAL_SUBREDDITS]
                if pro_hints:
                    findings.append(Finding(
                        kind="signal", source="reddit_social_intel",
                        title="Reddit profession hint: " + pro_hints[0],
                        url="https://www.reddit.com/user/" + handle + "/",
                        snippet="Reddit: active in " + ", ".join(["r/" + s for s in top_subs if s in PROFESSIONAL_SUBREDDITS]),
                        evidence="profile_page", tier=2,
                        data={"class": "employer",
                              "value": "reddit_profession=" + pro_hints[0]},
                    ))

                # Always report top subreddits
                findings.append(Finding(
                    kind="signal", source="reddit_social_intel",
                    title="Reddit top subs: " + ", ".join(["r/" + s for s in top_subs[:4]]),
                    url="https://www.reddit.com/user/" + handle + "/",
                    snippet="Reddit: most_active=" + ", ".join(top_subs[:5]),
                    evidence="profile_page", tier=2,
                    data={"class": "news",
                          "value": "reddit_subs=" + ", ".join(top_subs[:5])},
                ))

            # Timezone analysis
            if len(post_hours) >= 3:
                avg_hour = sum(post_hours) / len(post_hours)
                if 2 <= avg_hour <= 8:
                    tz_hint = "likely Asia (UTC+5 to +9)"
                elif 9 <= avg_hour <= 15:
                    tz_hint = "likely Europe (UTC+0 to +3)"
                elif 16 <= avg_hour <= 23:
                    tz_hint = "likely Americas (UTC-8 to -4)"
                else:
                    tz_hint = ""

                if tz_hint:
                    findings.append(Finding(
                        kind="signal", source="reddit_social_intel",
                        title="Reddit timezone: " + tz_hint,
                        url="https://www.reddit.com/user/" + handle + "/",
                        snippet="Reddit: avg_post_hour=" + str(round(avg_hour, 1)) + "UTC → " + tz_hint,
                        evidence="api_check", tier=2,
                        data={"class": "geo", "value": "timezone_hint=" + tz_hint},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="reddit_social_intel: no data for u/" + handle)
    return ModuleResult(findings=findings)
