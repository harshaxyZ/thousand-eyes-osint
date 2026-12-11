"""Social media archive intelligence — deleted posts, historical data.

Using Wayback Machine and archive services to find deleted/old social content:

  1. Wayback Machine for social profiles:
     GET http://web.archive.org/web/*/{platform_url}
     Check for historical profile data, old bios, old usernames

  2. Pushshift Reddit (even though Reddit blocked them):
     GET https://api.pushshift.io/reddit/search/comment/?author={handle}&size=5
     Historical Reddit comments even from deleted accounts
     (Note: Pushshift has limited access now)

  3. Archive.org for Twitter:
     Tweets were indexed before Twitter restricted archive crawling
     GET https://web.archive.org/web/*/{twitter_url}
     Old tweet URLs in snapshots

  4. Google Cache:
     Via searching: cache:{url}
     But Google Cache is deprecated as of early 2024

  5. Archive.today / archive.ph:
     GET https://archive.ph/newest/{url}
     Returns: most recent manual archive of URL
     People sometimes archive their own profiles

  6. Social media posts via Google Cache alternative:
     GET https://cachedview.nl/

  7. CrowdTangle (Facebook/Instagram archive — requires account):
     Skip

  8. Twitter/X deleted tweet detectors:
     GET https://api.twitter.com/2/tweets/deleted... (requires auth)
     But: Wayback Machine has many tweet snapshots
     GET http://web.archive.org/web/*/https://twitter.com/{handle}/status/*

  9. Politwoops (deleted politician tweets):
     GET https://www.politwoops.com/politician/{handle}

  10. TweetBeaver / Twitonomy (historical tweet analytics):
      Keyless basic data

This arm is specifically about finding historical/deleted content
that reveals more about the person than their current profile.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def social_media_archive(client: Client, seed: str) -> ModuleResult:
    """Social media archive: Wayback Machine historical profiles, old bios, deleted content."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="social_media_archive: no handle")

    findings: list[Finding] = []

    # Key platforms to check Wayback Machine for
    platforms = [
        ("twitter", "https://twitter.com/" + handle),
        ("reddit", "https://www.reddit.com/user/" + handle + "/about.json"),
        ("instagram", "https://www.instagram.com/" + handle + "/?__a=1"),
        ("linkedin", "https://www.linkedin.com/in/" + handle + "/"),
        ("github", "https://github.com/" + handle),
    ]

    for platform, url in platforms[:3]:
        try:
            # Get the most recent snapshot
            cdx = await client.get_json(
                "http://web.archive.org/cdx/search/cdx",
                params={
                    "url": url,
                    "output": "json",
                    "limit": "3",
                    "fl": "timestamp,statuscode",
                    "filter": "statuscode:200",
                    "from": "20150101",
                },
            )
            if isinstance(cdx, list) and len(cdx) >= 2:
                # Find timestamps
                timestamps = [str(row[0]) for row in cdx[1:] if isinstance(row, list) and len(row) >= 2]
                if timestamps:
                    first_ts = timestamps[0] if timestamps else ""
                    latest_ts = timestamps[-1] if timestamps else ""

                    if first_ts and len(first_ts) >= 8:
                        first_date = first_ts[:4] + "-" + first_ts[4:6] + "-" + first_ts[6:8]
                        archive_url = "https://web.archive.org/web/" + first_ts + "/" + url

                        findings.append(Finding(
                            kind="signal", source="social_media_archive",
                            title="Wayback: " + platform + " @" + handle + " first archived "
                                  + first_date + " (" + str(len(timestamps)) + " snapshots)",
                            url=archive_url,
                            snippet="Wayback: " + platform + " profile archived since " + first_date,
                            evidence="api_check", tier=1,
                            data={"class": "timeline",
                                  "value": platform + "_since=" + first_date},
                        ))
        except Exception:
            continue

    # 2. Archive.today check for recent manual archives
    try:
        at_resp = await client.get(
            "https://archive.ph/newest/https://twitter.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            follow_redirects=False,
        )
        if at_resp.status_code in (200, 302):
            archive_link = at_resp.headers.get("Location") or at_resp.url
            if "archive.ph" in str(archive_link) and "newest" not in str(archive_link):
                findings.append(Finding(
                    kind="signal", source="social_media_archive",
                    title="archive.ph: Twitter @" + handle + " manually archived",
                    url=str(archive_link),
                    snippet="archive.today manual archive of Twitter/" + handle,
                    evidence="profile_page", tier=2,
                    data={"class": "exposure"},
                ))
    except Exception:
        pass

    # 3. Pushshift Reddit API (limited but try)
    try:
        ps_data = await client.get_json(
            "https://api.pushshift.io/reddit/comment/search/",
            params={"author": handle, "size": "5", "sort": "asc"},
        )
        if isinstance(ps_data, dict) and ps_data.get("data"):
            comments = ps_data["data"]
            if comments:
                oldest = comments[0]
                oldest_ts = oldest.get("created_utc") or 0
                from datetime import datetime, timezone
                if oldest_ts:
                    oldest_date = datetime.fromtimestamp(oldest_ts, tz=timezone.utc).strftime("%Y-%m-%d")
                    findings.append(Finding(
                        kind="signal", source="social_media_archive",
                        title="Pushshift: Reddit @" + handle + " oldest comment " + oldest_date,
                        url="https://www.reddit.com/user/" + handle,
                        snippet="Pushshift: oldest reddit comment from " + oldest_date,
                        evidence="api_check", tier=2,
                        data={"class": "timeline", "value": "reddit_since=" + oldest_date},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="social_media_archive: no archive data for: " + handle)
    return ModuleResult(findings=findings)
