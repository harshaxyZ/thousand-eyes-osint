"""Activity clock — timezone and behavioral profile from post timestamps.

When someone posts on Reddit, GitHub, or any platform with public timestamps,
the posting pattern reveals:
  - What timezone they're in (peak activity hours)
  - Sleep/wake schedule
  - Working hours vs personal hours
  - Which days of the week they're most active

This arm analyzes timestamps from multiple sources to build an activity clock.
It runs against Reddit's JSON API (unauthenticated) for comment timestamps.

Methodology:
  1. Fetch last 100 Reddit comments (oldest to newest)
  2. Convert UTC timestamps to hours
  3. Build hourly histogram
  4. Identify peak hours → timezone inference
  5. Weekend vs weekday ratio → professional vs student pattern
"""
from __future__ import annotations

import datetime
import re
from collections import Counter

from ..http import Client, describe
from ..models import Finding, ModuleResult


def _infer_timezone(hour_counts: Counter) -> str:
    """Infer timezone from peak activity hours (UTC)."""
    if not hour_counts:
        return "Unknown"

    total = sum(hour_counts.values())
    if total < 10:
        return "Unknown (insufficient data)"

    # Find peak 4-hour window
    max_count = 0
    best_start = 0
    for start in range(24):
        window = sum(hour_counts.get((start + i) % 24, 0) for i in range(4))
        if window > max_count:
            max_count = window
            best_start = start

    peak_hour = hour_counts.most_common(1)[0][0]

    # Map peak UTC hour to timezone
    # Peak activity ≈ 10:00-18:00 local time
    # So local_noon ≈ peak_hour → UTC offset = local_noon - 12
    # peak_hour 14 UTC = UTC+2 noon (Europe)
    # peak_hour 18 UTC = UTC+8 (Asia evening)
    # peak_hour 22 UTC = UTC-2 (Americas afternoon)

    if 8 <= peak_hour <= 15:
        return "UTC±3 (Europe/Africa likely — peak at " + str(peak_hour) + ":00 UTC)"
    elif 16 <= peak_hour <= 21:
        return "UTC+5 to UTC+9 (Asia/IST likely — peak at " + str(peak_hour) + ":00 UTC)"
    elif (22 <= peak_hour <= 23) or (0 <= peak_hour <= 3):
        return "UTC-5 to UTC-8 (Americas likely — peak at " + str(peak_hour) + ":00 UTC)"
    elif 4 <= peak_hour <= 7:
        return "UTC-8 to UTC-12 (Pacific/Pacific Rim — peak at " + str(peak_hour) + ":00 UTC)"
    else:
        return "UTC peak at " + str(peak_hour) + ":00 (inconclusive)"


async def activity_clock(client: Client, seed: str) -> ModuleResult:
    """Analyze posting patterns to infer timezone and behavioral profile."""
    handle = seed.strip().lstrip("@").split("?")[0].split("/")[0]
    if not handle:
        return ModuleResult(skipped="activity_clock: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.reddit.com/user/" + handle

    # Fetch Reddit comment history
    timestamps: list[int] = []
    weekday_counts: Counter = Counter()
    hour_counts: Counter = Counter()
    subreddits: Counter = Counter()

    try:
        url = "https://www.reddit.com/u/" + handle + "/comments.json"
        resp = await client.get_json(
            url,
            params={"limit": "100"},
            headers={"User-Agent": "thousand-eyes/1.0 (OSINT self-audit)"},
        )
        if resp:
            children = ((resp.get("data") or {}).get("children") or [])
            for child in children:
                comment = (child.get("data") or {})
                ts = comment.get("created_utc")
                subreddit = comment.get("subreddit") or ""
                if ts:
                    timestamps.append(int(ts))
                    dt = datetime.datetime.fromtimestamp(int(ts), tz=datetime.timezone.utc)
                    hour_counts[dt.hour] += 1
                    weekday_counts[dt.weekday()] += 1  # 0=Monday, 6=Sunday
                if subreddit:
                    subreddits[subreddit] += 1
    except Exception:
        pass

    if len(timestamps) < 5:
        # Try GitHub events as fallback
        try:
            gh_resp = await client.get_json(
                "https://api.github.com/users/" + handle + "/events/public",
                params={"per_page": "100"},
                headers={"Accept": "application/vnd.github+json"},
            )
            if isinstance(gh_resp, list):
                for event in gh_resp:
                    created = event.get("created_at") or ""
                    m = re.match(r"\d{4}-\d{2}-\d{2}T(\d{2}):(\d{2}):", created)
                    if m:
                        hour = int(m.group(1))
                        hour_counts[hour] += 1
                        # Parse day of week
                        date_m = re.match(r"(\d{4})-(\d{2})-(\d{2})", created)
                        if date_m:
                            dt = datetime.datetime(int(date_m.group(1)),
                                                   int(date_m.group(2)),
                                                   int(date_m.group(3)),
                                                   tzinfo=datetime.timezone.utc)
                            weekday_counts[dt.weekday()] += 1
        except Exception:
            pass

    if not hour_counts:
        return ModuleResult(error="activity_clock: no timestamp data for " + handle)

    total_posts = sum(hour_counts.values())
    tz_guess = _infer_timezone(hour_counts)

    findings.append(Finding(
        kind="signal", source="activity_clock",
        title="Timezone: " + tz_guess,
        url=profile_url + "?tab=comments",
        snippet=("From " + str(total_posts) + " public posts. "
                 + "Peak hour (UTC): " + str(hour_counts.most_common(1)[0][0])),
        evidence="profile_page", tier=2,
        data={"class": "geo", "value": tz_guess, "field": "timezone"},
    ))

    # Weekend/weekday ratio
    weekend = weekday_counts.get(5, 0) + weekday_counts.get(6, 0)
    weekday = sum(weekday_counts.get(d, 0) for d in range(5))
    if weekday + weekend > 10:
        avg_weekend = weekend / 2 if weekend else 0
        avg_weekday = weekday / 5 if weekday else 0
        ratio_desc = ""
        if avg_weekend > avg_weekday * 1.5:
            ratio_desc = "heavy weekend activity — likely non-9-to-5 worker or student"
        elif avg_weekday > avg_weekend * 1.5:
            ratio_desc = "heavy weekday activity — typical working professional"
        else:
            ratio_desc = "balanced weekday/weekend activity"
        if ratio_desc:
            findings.append(Finding(
                kind="signal", source="activity_clock",
                title="Activity pattern: " + ratio_desc,
                url=profile_url,
                snippet=("weekend_avg=" + str(round(avg_weekend, 1))
                         + " weekday_avg=" + str(round(avg_weekday, 1))
                         + " — " + ratio_desc),
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": ratio_desc, "field": "history"},
            ))

    # Top subreddits (interests)
    if subreddits:
        top_subs = subreddits.most_common(5)
        sub_str = ", ".join("r/" + s + "(" + str(c) + ")" for s, c in top_subs)
        findings.append(Finding(
            kind="signal", source="activity_clock",
            title="Top Reddit communities: " + ", ".join("r/" + s for s, _ in top_subs),
            url=profile_url + "?tab=comments",
            snippet="Most active in: " + sub_str,
            evidence="profile_page", tier=2,
            data={"class": "metric", "value": sub_str, "field": "interest"},
        ))

    return ModuleResult(findings=findings)
