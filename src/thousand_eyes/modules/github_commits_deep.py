"""GitHub commit history deep mining — real names, emails, co-authors from git history.

Git commits are signed with name + email and permanently recorded.
Public repos expose this data via GitHub's Events and Commits API.

  1. GitHub Events API (keyless, 300 events):
     GET https://api.github.com/users/{handle}/events/public
     Returns: PushEvent commits → each has:
       - author.name: Real name used for git config
       - author.email: Commit email (may differ from account email!)
     This is GOLD — real names from real git operations.

  2. GitHub search API for email in commits:
     GET https://github.com/{handle}?tab=commits&search=
     Hard to scrape directly, but commit emails appear in git log format.

  3. Per-repo commit traversal:
     GET https://api.github.com/repos/{handle}/{repo}/commits?per_page=5
     Returns: commit author.email, author.name
     Multiple repos → multiple email addresses used (work + personal)

  4. Co-author extraction:
     Git 2.18+ supports Co-authored-by: trailers in commit messages
     GET commit detail → body → "Co-authored-by: Name <email>"
     Reveals team members and collaborators!

  5. GitHub noreply email → real username:
     {id}+{username}@users.noreply.github.com
     The {id} is the numeric GitHub user ID → confirmed identity

  6. Signed commits (GPG):
     commit.verification.payload → contains full GPG key info
     GPG keys are linked to emails (see ubuntu_keyserver arm)

The technique: scrape PushEvents → extract unique author emails/names.
Multiple repos = multiple commit emails = complete email history.
"""
from __future__ import annotations

import re
from collections import Counter

from ..http import Client
from ..models import Finding, ModuleResult


NOREPLY_RE = re.compile(r'^(\d+)\+(.+)@users\.noreply\.github\.com$')
CO_AUTHOR_RE = re.compile(r'Co-authored-by:\s*(.+?)\s*<([^>]+)>', re.MULTILINE)


async def github_commits_deep(client: Client, seed: str) -> ModuleResult:
    """Deep GitHub commit mining: real emails, names from git history, co-authors."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_commits_deep: no handle")

    findings: list[Finding] = []
    seen_emails: set[str] = set()
    seen_names: set[str] = set()

    # 1. Public events API — commit author data
    try:
        events = await client.get_json(
            "https://api.github.com/users/" + handle + "/events/public",
            params={"per_page": "100"},
            timeout=5.0,
        )
        if isinstance(events, list):
            for event in events:
                if event.get("type") != "PushEvent":
                    continue
                payload = event.get("payload") or {}
                commits = payload.get("commits") or []
                for commit in commits:
                    author = commit.get("author") or {}
                    name = author.get("name") or ""
                    email = (author.get("email") or "").lower()

                    if email and email not in seen_emails:
                        seen_emails.add(email)
                        # Check for noreply format
                        noreply_m = NOREPLY_RE.match(email)
                        if noreply_m:
                            gh_id = noreply_m.group(1)
                            gh_user = noreply_m.group(2)
                            findings.append(Finding(
                                kind="signal", source="github_commits_deep",
                                title="GitHub noreply email → confirmed ID " + gh_id,
                                url="https://github.com/" + handle,
                                snippet="Commit email: " + email + " confirms GitHub user ID=" + gh_id,
                                evidence="api_check", tier=1,
                                data={"class": "account", "platform": "github",
                                      "value": "id=" + gh_id},
                            ))
                        elif "@" in email:
                            findings.append(Finding(
                                kind="identity", source="github_commits_deep",
                                title="Real commit email: " + email,
                                url="https://github.com/" + handle,
                                snippet="Git commit author.email=" + email
                                        + " name=" + name,
                                evidence="api_check", tier=1,
                                data={"class": "email", "value": email},
                                emit_lead={"kind": "email", "value": email},
                            ))

                    if name and name not in seen_names and name.lower() != handle.lower():
                        seen_names.add(name)
                        if not re.match(r'^[a-zA-Z0-9_-]+$', name):  # Has spaces = real name
                            findings.append(Finding(
                                kind="identity", source="github_commits_deep",
                                title="Real name from git commit: " + name,
                                url="https://github.com/" + handle,
                                snippet="Git commit author.name=" + name,
                                evidence="api_check", tier=1,
                                data={"class": "name", "value": name},
                            ))

                    # Co-author extraction from commit message
                    message = commit.get("message") or ""
                    for co_name, co_email in CO_AUTHOR_RE.findall(message):
                        co_email_lower = co_email.lower()
                        if co_email_lower not in seen_emails and "@" in co_email_lower:
                            seen_emails.add(co_email_lower)
                            findings.append(Finding(
                                kind="signal", source="github_commits_deep",
                                title="Co-author: " + co_name.strip() + " <" + co_email_lower + ">",
                                url="https://github.com/" + handle,
                                snippet="Git co-author: " + co_name.strip() + " " + co_email_lower,
                                evidence="api_check", tier=2,
                                data={"class": "collaborator", "value": co_email_lower},
                            ))
    except Exception:
        pass

    # 2. Per-repo deep commits (top 3 repos by push date)
    if len(seen_emails) < 2:
        try:
            repos = await client.get_json(
                "https://api.github.com/users/" + handle + "/repos",
                params={"sort": "pushed", "per_page": "5", "type": "public"},
                timeout=4.0,
            )
            if isinstance(repos, list):
                for repo in repos[:3]:
                    repo_name = repo.get("name") or ""
                    if not repo_name:
                        continue
                    try:
                        commits = await client.get_json(
                            "https://api.github.com/repos/" + handle + "/" + repo_name + "/commits",
                            params={"author": handle, "per_page": "5"},
                            timeout=3.0,
                        )
                        if isinstance(commits, list):
                            for commit in commits:
                                commit_data = commit.get("commit") or {}
                                author = commit_data.get("author") or {}
                                email = (author.get("email") or "").lower()
                                name = author.get("name") or ""
                                if email and email not in seen_emails and "@" in email:
                                    noreply_m = NOREPLY_RE.match(email)
                                    if not noreply_m:
                                        seen_emails.add(email)
                                        findings.append(Finding(
                                            kind="identity", source="github_commits_deep",
                                            title="Repo commit email: " + email,
                                            url="https://github.com/" + handle + "/" + repo_name,
                                            snippet="Commit in " + repo_name + ": author.email=" + email,
                                            evidence="api_check", tier=1,
                                            data={"class": "email", "value": email},
                                            emit_lead={"kind": "email", "value": email},
                                        ))
                    except Exception:
                        continue
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="github_commits_deep: no commit data for: " + handle)
    return ModuleResult(findings=findings)
