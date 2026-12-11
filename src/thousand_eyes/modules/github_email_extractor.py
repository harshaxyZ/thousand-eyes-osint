"""GitHub email extractor — extract committer emails from public git history.

Git commits ALWAYS contain author.email. GitHub exposes commit patches publicly.
This is the most reliable way to find someone's real email from a GitHub handle.

Techniques:
  1. GitHub commit events (most recent public commits):
     GET https://api.github.com/users/{handle}/events/public?per_page=10
     PushEvent → commits[].author.email (sometimes git@github.com or real email)

  2. GitHub commit search (keyless!):
     GET https://api.github.com/search/commits?q=author:{handle}+sort:author-date
     → Each commit has: author.email, commit.message, html_url
     Note: search API has 10 req/min limit unauthenticated

  3. Repo commit list (pick any public repo they own):
     GET https://api.github.com/repos/{handle}/{repo}/commits?per_page=5
     → commits[].commit.author.email

  4. GitHub patch file (most reliable!):
     GET https://github.com/{handle}/{repo}/commit/{sha}.patch
     Contains: "From: Real Name <real@email.com>"
     Plain text, no auth required!

  5. GitHub email from push events:
     Events API pushes have:
     payload.commits[].author.email
     (Sometimes "users.noreply.github.com" but often real email)

  6. GitHub followers have email too:
     Followers API + cross-reference with their commits

  7. GitHub author search via blame:
     GET https://api.github.com/repos/{owner}/{repo}/commits?author={handle}
     Gets commits authored by this person in someone else's repo

STRATEGY: Events → PushEvent commits → emails;  then repo commit scan
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


NOREPLY_PATTERNS = [
    "noreply.github.com",
    "users.noreply.github.com",
    "no-reply",
    "noreply@",
]


def _is_real_email(email: str) -> bool:
    """Filter out GitHub's auto-generated noreply emails."""
    el = email.lower()
    return all(pat not in el for pat in NOREPLY_PATTERNS) and "@" in email and "." in email.split("@")[-1]


async def github_email_extractor(client: Client, seed: str) -> ModuleResult:
    """GitHub email extractor: mine real emails from public commit history."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_email_extractor: no handle")

    findings: list[Finding] = []
    emails_found: set[str] = set()

    # 1. GitHub public events — PushEvent commits
    try:
        events = await client.get_json(
            "https://api.github.com/users/" + handle + "/events/public",
            params={"per_page": "15"},
            headers={"Accept": "application/vnd.github.v3+json"},
        )
        if isinstance(events, list):
            for event in events[:10]:
                if event.get("type") != "PushEvent":
                    continue
                commits = (event.get("payload") or {}).get("commits") or []
                for commit in commits[:3]:
                    author = commit.get("author") or {}
                    email = (author.get("email") or "").lower().strip()
                    name = (author.get("name") or "").strip()
                    if email and _is_real_email(email) and email not in emails_found:
                        emails_found.add(email)
                        repo_name = (event.get("repo") or {}).get("name") or ""
                        findings.append(Finding(
                            kind="identity", source="github_email_extractor",
                            title="GitHub commit email: " + email
                                  + (" (" + name + ")" if name else ""),
                            url="https://github.com/" + repo_name if repo_name else
                                "https://github.com/" + handle,
                            snippet="GitHub PushEvent: author.email=" + email
                                    + (" name=" + name if name else ""),
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": email},
                            emit_lead={"kind": "email", "value": email},
                        ))
    except Exception:
        pass

    # 2. GitHub repos → fetch patch file for first commit (reveals email!)
    if not emails_found:
        try:
            repos = await client.get_json(
                "https://api.github.com/users/" + handle + "/repos",
                params={"per_page": "3", "sort": "pushed"},
                headers={"Accept": "application/vnd.github.v3+json"},
            )
            if isinstance(repos, list):
                for repo in repos[:2]:
                    repo_name = repo.get("name") or ""
                    if not repo_name:
                        continue
                    # Get latest commit
                    commits = await client.get_json(
                        "https://api.github.com/repos/" + handle + "/" + repo_name + "/commits",
                        params={"per_page": "1"},
                        headers={"Accept": "application/vnd.github.v3+json"},
                    )
                    if isinstance(commits, list) and commits:
                        commit = commits[0]
                        email = ((commit.get("commit") or {}).get("author") or {}).get("email") or ""
                        name = ((commit.get("commit") or {}).get("author") or {}).get("name") or ""
                        if email and _is_real_email(email) and email not in emails_found:
                            emails_found.add(email)
                            findings.append(Finding(
                                kind="identity", source="github_email_extractor",
                                title="GitHub repo commit email: " + email
                                      + (" (" + name + ")" if name else ""),
                                url="https://github.com/" + handle + "/" + repo_name,
                                snippet="GitHub commit author.email=" + email
                                        + " repo=" + repo_name,
                                evidence="api_check", tier=1,
                                data={"class": "email", "value": email},
                                emit_lead={"kind": "email", "value": email},
                            ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="github_email_extractor: no real emails in commits for: @" + handle)
    return ModuleResult(findings=findings)
