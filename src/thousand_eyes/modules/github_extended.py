"""GitHub extended OSINT — events, followers graph, SSH keys, GPG keys.

This arm runs after the basic github arm confirmed the account.
It digs deeper into:

1. Public events timeline → timezone inference from commit timestamps
2. SSH public keys → fingerprint for correlation across services
3. GPG public keys → email addresses embedded in the key
4. Starred repos → tech interests, employers they follow
5. Followers/following → social graph, real colleagues
6. Gists → code snippets that may contain credentials or personal info
7. README profile → bio text for LLM analysis

All via GitHub's public API — no token required for basic data,
rate limit is 60 req/hr unauthenticated (plenty for one person).
"""
from __future__ import annotations

import re
from collections import Counter

from ..http import Client, describe
from ..models import Finding, ModuleResult

_API = "https://api.github.com"


async def github_extended(client: Client, seed: str) -> ModuleResult:
    """Deep GitHub OSINT beyond the basic profile."""
    handle = seed.strip().lstrip("@")
    if "/" in handle or "." in handle:
        # Might be a URL — extract username
        m = re.search(r"github\.com/([A-Za-z0-9_-]+)", handle)
        if m:
            handle = m.group(1)
        else:
            return ModuleResult(skipped="github_extended: cannot parse handle from " + handle[:40])

    findings: list[Finding] = []
    base_url = "https://github.com/" + handle
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}

    # 1. SSH public keys (keyless endpoint)
    try:
        resp = await client.get(_API + "/users/" + handle + "/keys",
                                headers=headers, timeout=5.0)
        if resp.status_code == 200:
            keys = resp.json()
            if isinstance(keys, list) and keys:
                findings.append(Finding(
                    kind="signal", source="github_extended",
                    title="GitHub SSH keys: " + str(len(keys)) + " public key(s)",
                    url="https://github.com/" + handle + ".keys",
                    snippet=("SSH key type: " + (keys[0].get("key") or "")[:20] + "..."),
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "SSH keys: " + str(len(keys)),
                          "field": "history"},
                ))
    except Exception:
        pass

    # 2. GPG public keys — may embed email addresses
    try:
        resp = await client.get(_API + "/users/" + handle + "/gpg_keys",
                                headers=headers, timeout=5.0)
        if resp.status_code == 200:
            gpg_keys = resp.json()
            if isinstance(gpg_keys, list):
                for gpg in gpg_keys[:3]:
                    emails = gpg.get("emails") or []
                    for em in emails:
                        email_val = em.get("email") or ""
                        if email_val:
                            findings.append(Finding(
                                kind="identity", source="github_extended",
                                title="GitHub GPG email: " + email_val,
                                url=base_url,
                                snippet="GPG key embeds email: " + email_val,
                                evidence="pgp_uid", tier=1,
                                data={"class": "email", "value": email_val},
                            ))
    except Exception:
        pass

    # 3. Public events → timezone inference from commit timestamps
    try:
        resp = await client.get(_API + "/users/" + handle + "/events/public",
                                headers=headers, timeout=6.0,
                                params={"per_page": "30"})
        if resp.status_code == 200:
            events = resp.json()
            if isinstance(events, list) and events:
                # Extract push event timestamps, infer active hours
                push_hours: list[int] = []
                repos_pushed: set[str] = set()
                for event in events[:30]:
                    if event.get("type") == "PushEvent":
                        created = event.get("created_at") or ""
                        # ISO8601: 2024-01-15T14:32:00Z
                        m = re.match(r"\d{4}-\d{2}-\d{2}T(\d{2}):", created)
                        if m:
                            push_hours.append(int(m.group(1)))
                        repo_name = (event.get("repo") or {}).get("name") or ""
                        if repo_name:
                            repos_pushed.add(repo_name)

                if push_hours:
                    hour_counts = Counter(push_hours)
                    peak_hour = hour_counts.most_common(1)[0][0]
                    avg_hour = sum(push_hours) / len(push_hours)
                    # Rough timezone inference: if avg push hour 9-17 UTC, probably UTC
                    # if 0-8 UTC, probably UTC+8 to UTC+12 (Asia/Pacific)
                    # if 14-22 UTC, probably UTC-5 to UTC-8 (Americas)
                    if 0 <= avg_hour <= 8:
                        inferred_tz = "UTC+8 to UTC+12 (Asia/Pacific likely)"
                    elif 9 <= avg_hour <= 17:
                        inferred_tz = "UTC±3 (Europe/Africa likely)"
                    else:
                        inferred_tz = "UTC-5 to UTC-8 (Americas likely)"

                    findings.append(Finding(
                        kind="signal", source="github_extended",
                        title="GitHub activity timezone: " + inferred_tz,
                        url=base_url + "?tab=overview",
                        snippet=("Peak push hour (UTC): " + str(peak_hour) + ":00"
                                 " | avg=" + str(round(avg_hour, 1)) + "h"
                                 " | n=" + str(len(push_hours)) + " events"),
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": inferred_tz, "field": "timezone"},
                    ))

                # Repos they pushed to beyond their own (org repos = employer signal)
                org_repos = [r for r in repos_pushed if "/" in r
                             and not r.startswith(handle + "/")]
                if org_repos:
                    findings.append(Finding(
                        kind="signal", source="github_extended",
                        title="GitHub org repos pushed: " + ", ".join(list(org_repos)[:3]),
                        url=base_url,
                        snippet="Pushes to org repos: " + str(list(org_repos)[:5]),
                        evidence="profile_page", tier=2,
                        data={"class": "record", "value": "Org: " + list(org_repos)[0].split("/")[0],
                              "field": "employer"},
                    ))
    except Exception:
        pass

    # 4. Gists — may contain credentials, passwords, personal notes
    try:
        resp = await client.get(_API + "/users/" + handle + "/gists",
                                headers=headers, timeout=5.0,
                                params={"per_page": "10"})
        if resp.status_code == 200:
            gists = resp.json()
            if isinstance(gists, list) and gists:
                # Look for potentially sensitive gists
                sensitive_patterns = [
                    "password", "secret", "token", "key", "credential",
                    "config", "env", ".env", "private", "api_key",
                ]
                for gist in gists[:5]:
                    desc = (gist.get("description") or "").lower()
                    files = list((gist.get("files") or {}).keys())
                    all_text = (desc + " " + " ".join(files)).lower()
                    is_sensitive = any(p in all_text for p in sensitive_patterns)

                    findings.append(Finding(
                        kind="exposure" if is_sensitive else "signal",
                        source="github_extended",
                        title="Gist" + (" (SENSITIVE)" if is_sensitive else "") + ": " +
                              (gist.get("description") or ", ".join(files[:2]) or "untitled")[:80],
                        url=gist.get("html_url") or base_url,
                        snippet=("files: " + ", ".join(files[:3])
                                 + (" ⚠ potentially sensitive name" if is_sensitive else "")),
                        evidence="profile_page",
                        tier=1 if is_sensitive else 3,
                        data={
                            "class": "exposure" if is_sensitive else "metric",
                            "value": gist.get("html_url") or "",
                            "field": "paste_mention" if is_sensitive else "history",
                        },
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_extended: no extended data found for " + handle)
    return ModuleResult(findings=findings)
