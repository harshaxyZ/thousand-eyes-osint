"""GitHub contributions graph and commit analysis OSINT.

The GitHub contributions graph and commit metadata reveal a lot:
  1. Contribution streak: activity patterns → work schedule hints
  2. Most active repositories → employer/project affiliations
  3. Commit timestamps → timezone inference (when do they commit?)
  4. Co-authored commits → colleagues, team members
  5. Push history → what projects they work on
  6. Event feed: PushEvent, PullRequestEvent, IssueCommentEvent
     → cross-org contributions → employer pivot

The GitHub Events API is public (no auth, 300 requests/hour):
  - GET /users/{username}/events/public
  - Returns last 90 days of public activity

For each event:
  - repo.name → what projects they work on
  - actor.login → handle confirmation
  - PushEvent commits[].author.email → email from commit
  - PushEvent commits[].author.name → real name from commit

This often reveals real email addresses set in git config that people
forget to scrub from their public commits.
"""
from __future__ import annotations

import re
from collections import Counter
from typing import Any

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def github_contributions(client: Client, seed: str) -> ModuleResult:
    """GitHub events feed analysis: emails, timezone, orgs, colleagues."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_contributions: no handle")

    findings: list[Finding] = []

    try:
        events_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/events/public",
            params={"per_page": "100"},
            headers={"User-Agent": "OSINT-audit-selfcheck/1.0"},
            timeout=6.0,
        )
        if not isinstance(events_data, list):
            return ModuleResult(error="github_contributions: no events for @" + handle)

        events: list[dict[str, Any]] = events_data

        # Analyze push events for emails and names
        commit_emails: dict[str, int] = Counter()
        commit_names: dict[str, int] = Counter()
        repo_names: dict[str, int] = Counter()
        hours: list[int] = []

        for event in events:
            event_type = event.get("type") or ""
            repo = (event.get("repo") or {}).get("name") or ""
            created_at = event.get("created_at") or ""

            if repo:
                # Org/repo extraction
                if "/" in repo:
                    org, _ = repo.split("/", 1)
                    if org.lower() != handle.lower():
                        repo_names[org] += 1

            # Extract hour from timestamp
            if created_at and len(created_at) >= 13:
                try:
                    hour = int(created_at[11:13])
                    hours.append(hour)
                except ValueError:
                    pass

            if event_type == "PushEvent":
                payload = event.get("payload") or {}
                commits = payload.get("commits") or []
                for commit in commits:
                    author = commit.get("author") or {}
                    em = (author.get("email") or "").lower()
                    name = author.get("name") or ""
                    if em and not em.endswith("noreply.github.com"):
                        commit_emails[em] += 1
                    if name and name.lower() not in (handle.lower(),
                                                     handle.lower().replace("-", " "),
                                                     "unknown"):
                        commit_names[name] += 1

        # Report emails from commits
        for em, count in commit_emails.most_common(3):
            prefix = em.split("@")[0]
            if prefix not in ("git", "root", "admin", "user", "noreply"):
                findings.append(Finding(
                    kind="identity", source="github_contributions",
                    title="Git commit email: " + em + " (" + str(count) + " commits)",
                    url="https://github.com/" + handle,
                    snippet="Email from git commits: " + em + " x" + str(count),
                    evidence="profile_page", tier=1,
                    data={"class": "email", "value": em},
                    emit_lead={"kind": "email", "value": em},
                ))

        # Report real names from commits
        for name, count in commit_names.most_common(2):
            if len(name) > 2:
                findings.append(Finding(
                    kind="identity", source="github_contributions",
                    title="Git commit author name: " + name,
                    url="https://github.com/" + handle,
                    snippet="Real name from git commits: " + name + " x" + str(count),
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": name},
                ))

        # Active orgs (employer pivot)
        for org, count in repo_names.most_common(3):
            if count >= 2:
                findings.append(Finding(
                    kind="signal", source="github_contributions",
                    title="GitHub active org: " + org + " (" + str(count) + " events)",
                    url="https://github.com/" + org,
                    snippet="Contributes to org: " + org + " (" + str(count) + " events)",
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": org},
                ))

        # Timezone hint from commit hours
        if hours:
            avg_hour = sum(hours) / len(hours)
            # UTC offset guess: most devs commit between 9-18 local time
            # Average commit hour in UTC → timezone estimate
            # 9-18 local → offset = local_avg - UTC_avg
            if 0 <= avg_hour <= 23:
                # Peak hours UTC → timezone
                if 13 <= avg_hour <= 20:  # UTC afternoon = UTC/EU devs
                    tz_hint = "UTC/Europe"
                elif 20 <= avg_hour or avg_hour <= 4:  # UTC evening = Americas
                    tz_hint = "Americas (UTC-5 to UTC-8)"
                elif 2 <= avg_hour <= 10:  # UTC early morning = Asia/Pacific
                    tz_hint = "Asia/Pacific (UTC+5 to UTC+9)"
                else:
                    tz_hint = "unclear"

                if tz_hint != "unclear":
                    findings.append(Finding(
                        kind="signal", source="github_contributions",
                        title="Git timezone hint: " + tz_hint,
                        url="https://github.com/" + handle,
                        snippet="Average commit hour (UTC): " + f"{avg_hour:.1f}"
                                + " → timezone likely: " + tz_hint,
                        evidence="profile_page", tier=3,
                        data={"class": "geo", "value": "tz_hint=" + tz_hint},
                    ))

        total_events = len(events)
        if total_events > 0:
            findings.append(Finding(
                kind="signal", source="github_contributions",
                title="GitHub activity: " + str(total_events) + " public events",
                url="https://github.com/" + handle,
                snippet="GitHub public events (last 90 days): " + str(total_events),
                evidence="profile_page", tier=3,
                data={"class": "metric",
                      "value": str(total_events) + " GitHub events",
                      "field": "activity"},
            ))

    except Exception as exc:
        return ModuleResult(error="github_contributions: " + describe(exc))

    if not findings:
        return ModuleResult(error="github_contributions: no contribution data for @" + handle)
    return ModuleResult(findings=findings)
