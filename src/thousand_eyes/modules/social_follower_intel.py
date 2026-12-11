"""Social media follower/following cross-reference intelligence.

When someone follows specific accounts or is followed by specific people,
it creates a social graph. Even limited follower analysis reveals:
  1. Twitter/X: who follows them? Who do they follow?
     - Following list often includes their employer's official account
     - Following includes colleagues, friends, family
  2. GitHub: following list = peer developers → employer/team inference
  3. Instagram: limited public data, but following count + follower ratio

The key insight from a hacker's POV:
  - People follow accounts relevant to their life: employer, local news,
    sports team, school, neighborhood groups
  - Following a company official account is a strong employer signal
  - Following only 50 accounts? They're very intentional.

This arm uses:
  - GitHub following list (public API, no auth): fetch all followings
    for handles with <200 followings; filter for orgs
  - Reddit mutual connections via subreddit membership
  - Twitter/X follower counts via HTML scrape (no API key)
  - Mastodon following list (public if profile is public)
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def social_follower_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub following list + social follower count analysis."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="social_follower_intel: no handle")

    findings: list[Finding] = []

    # 1. GitHub following list (orgs and notable accounts)
    try:
        # First get user info to check following count
        user_data = await client.get_json(
            "https://api.github.com/users/" + handle,
            headers={"User-Agent": "OSINT-audit-selfcheck/1.0"},
            timeout=4.0,
        )
        if isinstance(user_data, dict):
            following_count = user_data.get("following") or 0
            followers_count = user_data.get("followers") or 0
            company = user_data.get("company") or ""

            # Only fetch following if manageable number
            if 0 < following_count <= 500:
                following_data = await client.get_json(
                    "https://api.github.com/users/" + handle + "/following",
                    params={"per_page": "100"},
                    headers={"User-Agent": "OSINT-audit-selfcheck/1.0"},
                    timeout=5.0,
                )
                if isinstance(following_data, list):
                    org_logins: list[str] = []
                    for f in following_data:
                        login = (f.get("login") or "").lower()
                        # GitHub orgs have type "Organization"
                        if f.get("type") == "Organization":
                            org_logins.append(login)

                    if org_logins:
                        findings.append(Finding(
                            kind="signal", source="social_follower_intel",
                            title="GitHub follows " + str(len(org_logins)) + " orgs: "
                                  + ", ".join(org_logins[:3]),
                            url="https://github.com/" + handle + "?tab=following",
                            snippet="Follows GitHub orgs: " + ", ".join(org_logins[:5]),
                            evidence="profile_page", tier=2,
                            data={"class": "employer",
                                  "value": "follows_orgs=" + ",".join(org_logins[:3])},
                        ))
                        # Most likely employer = org they follow
                        if len(org_logins) == 1 or (company and org_logins[0] in company.lower()):
                            findings.append(Finding(
                                kind="identity", source="social_follower_intel",
                                title="Likely employer (GitHub follows): " + org_logins[0],
                                url="https://github.com/" + org_logins[0],
                                snippet="GitHub follows single org = likely employer: " + org_logins[0],
                                evidence="profile_page", tier=2,
                                data={"class": "employer", "value": org_logins[0]},
                            ))

            if followers_count > 0:
                findings.append(Finding(
                    kind="signal", source="social_follower_intel",
                    title="GitHub: " + str(followers_count) + " followers / " + str(following_count) + " following",
                    url="https://github.com/" + handle,
                    snippet="GitHub followers=" + str(followers_count) + " following=" + str(following_count),
                    evidence="profile_page", tier=3,
                    data={"class": "metric",
                          "value": str(followers_count) + " GH followers"},
                ))
    except Exception:
        pass

    # 2. Twitter follower count via HTML
    try:
        tw_resp = await client.get(
            "https://nitter.privacydev.net/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if tw_resp.status_code == 200:
            html = tw_resp.text
            followers_m = re.search(r'(\d[\d,]+)\s*Followers', html, re.IGNORECASE)
            following_m = re.search(r'(\d[\d,]+)\s*Following', html, re.IGNORECASE)
            tweets_m = re.search(r'(\d[\d,]+)\s*Tweets', html, re.IGNORECASE)

            if followers_m:
                fc = followers_m.group(1).replace(",", "")
                findings.append(Finding(
                    kind="signal", source="social_follower_intel",
                    title="Twitter: " + followers_m.group(1) + " followers",
                    url="https://twitter.com/" + handle,
                    snippet="Twitter followers=" + fc
                            + (" following=" + following_m.group(1) if following_m else "")
                            + (" tweets=" + tweets_m.group(1) if tweets_m else ""),
                    evidence="profile_page", tier=3,
                    data={"class": "metric",
                          "value": fc + " Twitter followers",
                          "field": "influence"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="social_follower_intel: no follower data for @" + handle)
    return ModuleResult(findings=findings)
