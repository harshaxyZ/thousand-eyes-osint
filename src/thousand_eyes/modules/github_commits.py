"""GitHub commit email harvesting — extract real email from public commits.

When someone pushes to GitHub, their git config email is embedded in the
commit metadata. GitHub exposes this via:
  - /repos/{owner}/{repo}/commits/{sha} → author.email
  - /users/{handle}/events (PushEvent) → commits[].author.email

This is HIGH VALUE because:
  1. Many developers don't know their git commit email is public
  2. The email is often their PRIMARY email (not obfuscated)
  3. This email unlocks ALL email-based investigation arms
  4. Some devs have multiple email addresses visible across different repos

Also extracts:
  - Co-author emails from "Co-Authored-By:" trailers
  - Commit author names (may differ from display name)
  - Signing key IDs from signed commits
"""
from __future__ import annotations

import re
from collections import Counter

from ..http import Client, describe
from ..models import Finding, ModuleResult

_GITHUB = "https://api.github.com"


async def github_commits(client: Client, seed: str) -> ModuleResult:
    """Extract emails and identities from GitHub commit history."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_commits: no handle")

    findings: list[Finding] = []
    emails_found: Counter = Counter()
    names_found: Counter = Counter()

    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}

    # 1. PushEvents from public event stream (most recent 100 events, 3 pages)
    for page in range(1, 4):
        try:
            events = await client.get_json(
                _GITHUB + "/users/" + handle + "/events/public",
                params={"per_page": "100", "page": str(page)},
                headers=headers,
                timeout=6.0,
            )
            if not events or not isinstance(events, list):
                break

            for event in events:
                if event.get("type") != "PushEvent":
                    continue
                payload = event.get("payload") or {}
                commits = payload.get("commits") or []
                for commit in commits:
                    author = commit.get("author") or {}
                    email = author.get("email") or ""
                    name = author.get("name") or ""
                    message = commit.get("message") or ""

                    if email and "@" in email and "noreply" not in email:
                        emails_found[email] += 1
                    if name:
                        names_found[name] += 1

                    # Co-authored-by trailers
                    for m in re.finditer(
                        r"Co-[Aa]uthored-[Bb]y:\s*(.+?)\s*<([^>]+)>",
                        message
                    ):
                        coname, coemail = m.group(1).strip(), m.group(2).strip()
                        if coemail and "@" in coemail and "noreply" not in coemail:
                            emails_found[coemail] += 1
                        if coname:
                            names_found[coname] += 1

            if len(events) < 100:
                break
        except Exception:
            break

    # 2. If no emails from events, try first few repos' recent commits
    if not emails_found:
        try:
            repos = await client.get_json(
                _GITHUB + "/users/" + handle + "/repos",
                params={"sort": "pushed", "per_page": "5"},
                headers=headers,
                timeout=5.0,
            )
            if isinstance(repos, list):
                for repo in repos[:3]:
                    repo_name = repo.get("name") or ""
                    if not repo_name:
                        continue
                    try:
                        commits = await client.get_json(
                            _GITHUB + "/repos/" + handle + "/" + repo_name + "/commits",
                            params={"author": handle, "per_page": "5"},
                            headers=headers,
                            timeout=5.0,
                        )
                        if not isinstance(commits, list):
                            continue
                        for commit in commits[:5]:
                            commit_detail = commit.get("commit") or {}
                            author = commit_detail.get("author") or {}
                            email = author.get("email") or ""
                            name = author.get("name") or ""
                            if email and "@" in email and "noreply" not in email:
                                emails_found[email] += 1
                            if name:
                                names_found[name] += 1
                    except Exception:
                        continue
        except Exception:
            pass

    # Emit findings
    profile_url = "https://github.com/" + handle

    for email, count in emails_found.most_common(5):
        findings.append(Finding(
            kind="identity", source="github_commits",
            title="GitHub commit email: " + email,
            url=profile_url,
            snippet=("Found in " + str(count) + " commits by @" + handle),
            evidence="email_keyed",
            tier=1,
            data={"class": "email", "value": email,
                  "emit_lead": {"kind": "email", "value": email}},
        ))

    for name, count in names_found.most_common(3):
        # Skip if same as handle
        if name.lower() == handle.lower():
            continue
        findings.append(Finding(
            kind="identity", source="github_commits",
            title="GitHub commit name: " + name,
            url=profile_url,
            snippet=("Commit author name '" + name + "' in " + str(count) + " commits"),
            evidence="profile_page", tier=2,
            data={"class": "name", "value": name},
        ))

    if not findings:
        return ModuleResult(error="github_commits: no commit emails found for @" + handle
                            + " (may use noreply email)")
    return ModuleResult(findings=findings)
