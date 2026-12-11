"""GitHub code search deep — find leaked credentials, real emails, configs.

GitHub's search API is incredibly powerful for OSINT:
  1. Find files containing an email address:
     GET /search/code?q={email}&type=code
     Returns: repos where the email appears in source code
     Context: configs, READMEs, .gitconfig files

  2. Find .gitconfig files with specific name:
     GET /search/code?q=filename:.gitconfig+email={email}
     .gitconfig explicitly stores: user.name, user.email
     This is the most reliable way to find someone's real name from email

  3. Find SSH public keys in repos:
     GET /search/code?q=extension:pub+ssh-rsa+{email_prefix}
     SSH public key comments often contain email or hostname

  4. Find API configs/secrets (never log these, just count):
     For self-audit: check if YOUR email appears in any config files

  5. Cross-reference: find handle in commit messages:
     GET /search/commits?q=author:{handle}+author-email:{email}
     Requires email auth but basic search doesn't

  6. Code searching by real name:
     GET /search/code?q="{first+last}"
     Finds READMEs, acknowledgments, copyright notices
     "Copyright (c) 2023 John Doe" → real name confirmation

  7. GitHub advanced code search:
     Language-specific patterns:
     - Python: "John Doe" in setup.py author fields
     - package.json "author" field: {"name": "John Doe", "email": ...}
     - pyproject.toml: authors = [{name = "John Doe", email = "..."}]

This arm takes email seed + enriches with real name from .gitconfig files.
Also takes name seed to find copyright/author attributions.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def github_deep_search(client: Client, seed: str) -> ModuleResult:
    """GitHub code search: .gitconfig email extraction + name attribution search."""
    query = seed.strip()
    if not query:
        return ModuleResult(skipped="github_deep_search: no query")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "thousand-eyes-osint/1.0",
        "Accept": "application/vnd.github.v3+json",
    }

    is_email = "@" in query

    # 1. For email: search for .gitconfig files with this email
    if is_email:
        try:
            gitconfig_data = await client.get_json(
                "https://api.github.com/search/code",
                params={"q": query + " filename:.gitconfig", "per_page": "5"},
                headers=headers,
                timeout=5.0,
            )
            if isinstance(gitconfig_data, dict):
                total = gitconfig_data.get("total_count") or 0
                items = gitconfig_data.get("items") or []
                if total and items:
                    findings.append(Finding(
                        kind="signal", source="github_deep_search",
                        title="GitHub: email " + query + " in " + str(total)
                              + " .gitconfig files",
                        url="https://github.com/search?q=" + query + "+filename%3A.gitconfig",
                        snippet="GitHub code search: " + query + " in .gitconfig files count=" + str(total),
                        evidence="profile_page", tier=2,
                        data={"class": "metric",
                              "value": "gitconfig_appearances=" + str(total)},
                    ))

                    # Fetch first .gitconfig to extract real name
                    for item in items[:2]:
                        raw_url = item.get("url") or ""
                        html_url = item.get("html_url") or ""
                        git_url = raw_url.replace("https://api.github.com/repos/", "https://raw.githubusercontent.com/").replace("/contents/", "/").replace("/git/blobs/", "/")
                        try:
                            # Use the HTML URL to get raw content
                            repo_full = "/".join(html_url.split("/")[3:5]) if html_url else ""
                            filepath = "/".join(html_url.split("/")[7:]) if html_url else ""
                            if repo_full:
                                raw_resp = await client.get(
                                    "https://raw.githubusercontent.com/" + repo_full + "/main/" + filepath,
                                    timeout=3.0,
                                )
                                if raw_resp.status_code == 200:
                                    content = raw_resp.text
                                    name_m = re.search(r'name\s*=\s*([^\n]{2,80})', content, re.I)
                                    email_m = re.search(r'email\s*=\s*([^\s\n]{5,100})', content, re.I)
                                    if name_m:
                                        real_name = name_m.group(1).strip()
                                        if real_name and not real_name.startswith("{"):
                                            findings.append(Finding(
                                                kind="identity", source="github_deep_search",
                                                title="Git config name: " + real_name,
                                                url=html_url,
                                                snippet=".gitconfig user.name=" + real_name,
                                                evidence="profile_page", tier=1,
                                                data={"class": "name", "value": real_name},
                                            ))
                        except Exception:
                            continue
        except Exception:
            pass

        # 2. Email in package.json author fields
        try:
            pkg_data = await client.get_json(
                "https://api.github.com/search/code",
                params={"q": query + " filename:package.json in:file", "per_page": "3"},
                headers=headers,
                timeout=5.0,
            )
            if isinstance(pkg_data, dict):
                total = pkg_data.get("total_count") or 0
                if total:
                    findings.append(Finding(
                        kind="signal", source="github_deep_search",
                        title="GitHub: email in " + str(total) + " package.json files",
                        url="https://github.com/search?q=" + query + "+filename%3Apackage.json",
                        snippet="GitHub: email=" + query + " in package.json files=" + str(total),
                        evidence="profile_page", tier=2,
                        data={"class": "metric",
                              "value": "package_json_appearances=" + str(total)},
                    ))
        except Exception:
            pass

    # 3. For name: search copyright/author attributions
    if not is_email and " " in query:
        try:
            name_data = await client.get_json(
                "https://api.github.com/search/code",
                params={"q": '"' + query + '"', "per_page": "5"},
                headers=headers,
                timeout=5.0,
            )
            if isinstance(name_data, dict):
                total = name_data.get("total_count") or 0
                if total:
                    items = name_data.get("items") or []
                    repos = list({item.get("repository", {}).get("full_name", "")
                                  for item in items if item.get("repository")})[:3]
                    findings.append(Finding(
                        kind="signal", source="github_deep_search",
                        title="GitHub: name '" + query + "' in " + str(total) + " code files",
                        url="https://github.com/search?q=" + query,
                        snippet="GitHub code: name=" + query + " appearances=" + str(total)
                                + " repos=" + str(repos),
                        evidence="profile_page", tier=2,
                        data={"class": "metric",
                              "value": "code_appearances=" + str(total)},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="github_deep_search: no code results for: " + query)
    return ModuleResult(findings=findings)
