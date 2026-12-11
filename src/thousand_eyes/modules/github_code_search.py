"""GitHub code search — find email addresses committed in public repos.

GitHub's code search API (keyless!):
  GET https://api.github.com/search/code?q={email}+in:file&per_page=5

This is GOLD: developers often commit their email addresses in:
  - package.json "author" fields
  - .npmrc files
  - git config in repos
  - README files
  - pyproject.toml / setup.py
  - .mailmap files
  - commit signature files

Also search for:
  - SSH public keys in repos (.pub files)
  - API keys (accidentally committed — we don't extract but note repos)
  - Contact info in README files

For handles, search for their handle in code:
  - Twitter links: "twitter.com/{handle}"
  - Website references: "{domain}" in code
  - Contact info blocks

NOTE: GitHub code search has rate limits (10/min unauth).
We make at most 1-2 requests.
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def github_code_search(client: Client, seed: str) -> ModuleResult:
    """GitHub code search: find email/handle in public repo code."""
    seed = seed.strip()
    if not seed or len(seed) < 3:
        return ModuleResult(skipped="github_code_search: too short")

    findings: list[Finding] = []
    is_email = "@" in seed and "." in seed.split("@")[-1]

    # GitHub code search API (keyless, rate limited)
    try:
        query = '"' + seed + '"' if is_email else '"' + seed + '"'
        gh_code = await client.get_json(
            "https://api.github.com/search/code?q=" + quote_plus(query)
            + "+in:file&per_page=5&sort=indexed",
            headers={"Accept": "application/vnd.github.v3+json",
                     "User-Agent": "Mozilla/5.0"},
        )
        if isinstance(gh_code, dict):
            total = gh_code.get("total_count") or 0
            items = gh_code.get("items") or []

            if total > 0:
                findings.append(Finding(
                    kind="signal", source="github_code_search",
                    title="GitHub code: " + str(total) + " file(s) contain: " + seed[:40],
                    url="https://github.com/search?q=" + quote_plus('"' + seed + '"') + "&type=code",
                    snippet="GitHub code_search: query=" + seed[:40] + " total=" + str(total),
                    evidence="api_check", tier=1,
                    data={"class": "exposure",
                          "value": "github_code_hits=" + str(total) + " seed=" + seed[:40]},
                ))

                # Mine individual results
                for item in items[:3]:
                    repo_name = (item.get("repository") or {}).get("full_name") or ""
                    file_path = item.get("path") or ""
                    html_url = item.get("html_url") or ""

                    # Check if it's a package.json / setup.py / pyproject.toml (high value)
                    is_high_value = any(fn in file_path for fn in [
                        "package.json", "setup.py", "pyproject.toml", ".mailmap",
                        "setup.cfg", "composer.json", "README", "readme", "CONTACT",
                    ])

                    if repo_name:
                        findings.append(Finding(
                            kind="signal", source="github_code_search",
                            title=("HIGH: " if is_high_value else "") + "GitHub repo: " + repo_name + " → " + file_path[:30],
                            url=html_url or "https://github.com/" + repo_name,
                            snippet="GitHub code: repo=" + repo_name + " file=" + file_path[:40],
                            evidence="api_check", tier=1 if is_high_value else 2,
                            data={"class": "exposure",
                                  "value": "github_code_repo=" + repo_name + " file=" + file_path[:40]},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_code_search: no code hits for: " + seed)
    return ModuleResult(findings=findings)
