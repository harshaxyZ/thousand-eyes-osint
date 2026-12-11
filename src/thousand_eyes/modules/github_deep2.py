"""GitHub deep intelligence v2 — commit history, gist mining, wiki pages.

More advanced GitHub OSINT:

  1. GitHub Search API (keyless!):
     GET https://api.github.com/search/commits?q=author:{handle}&sort=author-date
     Returns: commits with committer email from git history!
     Requires Accept: application/vnd.github.cloak-preview

  2. GitHub Gists — public code snippets:
     GET https://api.github.com/users/{handle}/gists?per_page=10
     Returns: gist files, descriptions
     Mine: email addresses, API keys (!), code snippets, blog drafts

  3. GitHub Topics/Tags user follows:
     GET https://github.com/{handle}?tab=stars
     Scrape: starred repos → tech interests

  4. GitHub Discussions authored:
     GET https://github.com/{handle}?tab=discussions
     Not easily enumerable via API

  5. GitHub Social preview:
     GET https://github.com/{handle}
     JSON in page: location, company, website, email, twitter_username, bio

  6. GitHub GraphQL (keyless basic):
     POST https://api.github.com/graphql
     Query: {user(login: "{handle}") {name bio company email websiteUrl twitterUsername location}}
     (Requires auth in some cases)

  7. GitHub followers → find coworkers:
     GET https://api.github.com/users/{handle}/followers
     → Each follower could be coworker/collaborator

  8. GitHub Repository Insights:
     GET https://api.github.com/repos/{handle}/{repo}/contributors
     → Find other contributors to their repos

  9. GitHub Packages:
     GET https://api.github.com/users/{handle}/packages
     → Published packages (npm, docker, etc.) → real email in package.json

  10. GitHub Hovercard:
       GET https://github.com/users/{handle}/hovercard
       Returns: quick profile data

  11. GitHub SSH Keys (keyless!):
       GET https://github.com/{handle}.keys
       Returns: SSH public keys
       The key fingerprint can be tracked across servers!
       If they also upload to authorized_keys on servers → tracks server access

  12. GitHub Bio → email extraction:
       Already done in github_advanced3.py

  13. GitHub Package JSON (NPM) email:
       Search for package.json in repos → author email
       GET https://api.github.com/repos/{handle}/{repo}/contents/package.json

STRATEGY: GitHub SSH keys (fingerprint tracking!), Gists (email/API key mining), search commits
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def github_deep2(client: Client, seed: str) -> ModuleResult:
    """GitHub deep v2: SSH key fingerprints, gist mining, package.json email."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_deep2: no handle")

    findings: list[Finding] = []
    headers = {"Accept": "application/vnd.github.v3+json",
               "User-Agent": "Mozilla/5.0"}

    # 1. GitHub SSH public keys (fingerprints for tracking!)
    try:
        keys_resp = await client.get(
            "https://github.com/" + handle + ".keys",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if keys_resp.status_code == 200:
            keys_text = keys_resp.text.strip()
            if keys_text and "not found" not in keys_text.lower():
                key_lines = [l.strip() for l in keys_text.split('\n') if l.strip()]
                if key_lines:
                    # Extract key type and partial key for fingerprint-like ID
                    for idx, key_line in enumerate(key_lines[:3]):
                        parts = key_line.split()
                        if len(parts) >= 2:
                            key_type = parts[0]
                            key_prefix = parts[1][:20] + "..."
                            # Optional comment in key (can be email/hostname!)
                            key_comment = parts[2] if len(parts) > 2 else ""

                            findings.append(Finding(
                                kind="signal", source="github_deep2",
                                title="GitHub SSH key " + str(idx+1) + ": " + key_type
                                      + (" comment=" + key_comment if key_comment else ""),
                                url="https://github.com/" + handle + ".keys",
                                snippet="GitHub SSH: type=" + key_type
                                        + " prefix=" + key_prefix
                                        + (" comment=" + key_comment if key_comment else ""),
                                evidence="api_check", tier=2,
                                data={"class": "tech",
                                      "value": "github_ssh_key=" + key_type + " " + key_prefix
                                               + (" comment=" + key_comment if key_comment else "")},
                            ))

                            # If comment is an email
                            if key_comment and "@" in key_comment and "." in key_comment:
                                findings.append(Finding(
                                    kind="identity", source="github_deep2",
                                    title="GitHub SSH key email: " + key_comment,
                                    url="https://github.com/" + handle + ".keys",
                                    snippet="GitHub SSH key comment: " + key_comment,
                                    evidence="api_check", tier=1,
                                    data={"class": "email", "value": key_comment.lower()},
                                    emit_lead={"kind": "email", "value": key_comment.lower()},
                                ))
    except Exception:
        pass

    # 2. GitHub Gists — mine for emails, URLs, API key patterns
    try:
        gists_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/gists?per_page=5",
            headers=headers,
        )
        if isinstance(gists_data, list) and gists_data:
            gist_count = len(gists_data)
            findings.append(Finding(
                kind="signal", source="github_deep2",
                title="GitHub Gists: @" + handle + " has " + str(gist_count) + " public gists",
                url="https://gist.github.com/" + handle,
                snippet="GitHub: " + str(gist_count) + " public gists",
                evidence="api_check", tier=2,
                data={"class": "account", "platform": "github_gist",
                      "value": "gist_count=" + str(gist_count)},
            ))

            # Check gist descriptions for interesting data
            for gist in gists_data[:3]:
                desc = gist.get("description") or ""
                files = gist.get("files") or {}
                file_names = list(files.keys())[:3]

                # Look for email in descriptions
                for text in [desc] + [f.get("filename", "") for f in files.values()]:
                    email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
                    if email_m:
                        email = email_m.group(0).lower()
                        if "noreply" not in email and "example" not in email:
                            findings.append(Finding(
                                kind="identity", source="github_deep2",
                                title="GitHub Gist email: " + email,
                                url=gist.get("html_url") or "https://gist.github.com/" + handle,
                                snippet="Gist desc: " + desc[:60],
                                evidence="api_check", tier=1,
                                data={"class": "email", "value": email},
                                emit_lead={"kind": "email", "value": email},
                            ))
                            break
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_deep2: no additional GitHub data for: @" + handle)
    return ModuleResult(findings=findings)
