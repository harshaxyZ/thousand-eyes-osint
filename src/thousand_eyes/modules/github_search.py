"""GitHub code search — find email/handle in public repositories.

This is different from the github_user arm which looks at profiles.
Here we search the full code index for mentions of the email or handle,
which can find:
  - Leaked credentials in config files
  - Email in package.json, setup.py, Makefile
  - Handle in README.md, CONTRIBUTORS
  - API keys and tokens (we report the fact of exposure, not the value)
  - Old commits with an email that the person tried to delete

Hacker relevance: committer email in public repos is THE strongest anchor
for identity — it proves a real person with that email authored real code.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_API = "https://api.github.com/search/code"
_COMMIT_API = "https://api.github.com/search/commits"
_HEADERS = {"Accept": "application/vnd.github.v3+json",
            "User-Agent": "thousand-eyes/1.0"}

_SENSITIVE_PATTERNS = [
    r'password\s*[=:]\s*["\']?[^\s"\']{6,}',
    r'secret\s*[=:]\s*["\']?[^\s"\']{6,}',
    r'api[_-]?key\s*[=:]\s*["\']?[^\s"\']{10,}',
    r'token\s*[=:]\s*["\']?[^\s"\']{10,}',
]


def _has_sensitive(text: str) -> bool:
    low = text.lower()
    return any(re.search(p, low) for p in _SENSITIVE_PATTERNS)


async def github_code_search(client: Client, seed: str) -> ModuleResult:
    """Search GitHub code for email or handle mentions."""
    is_email = "@" in seed
    findings: list[Finding] = []
    errors: list[str] = []

    # Code search query
    q = f'"{seed}"' if is_email else f'"{seed}" in:file'
    try:
        data = await client.get_json(_API,
            params={"q": q, "per_page": "10", "sort": "indexed"},
            headers=_HEADERS, timeout=10.0)
    except Exception as exc:
        errors.append("code search: " + describe(exc)[:60])
        data = None

    if data and isinstance(data.get("items"), list):
        for item in data["items"][:8]:
            repo = (item.get("repository") or {})
            repo_full = repo.get("full_name", "")
            file_path = item.get("path", "")
            html_url = item.get("html_url") or repo.get("html_url", "")
            if not repo_full:
                continue
            # Is this a sensitive file? Flag it differently
            sensitive_file = any(x in file_path.lower() for x in
                                  (".env", "config", "secret", "credential", "password", "key"))
            if sensitive_file:
                findings.append(Finding(
                    kind="exposure",
                    source="github_code_search",
                    title="Potential credential exposure: " + repo_full + "/" + file_path,
                    url=html_url,
                    snippet="seed found in potentially sensitive file",
                    evidence="body_named",
                    tier=2,
                    data={"class": "exposure", "value": "GitHub: " + repo_full + "/" + file_path,
                          "field": "paste_mention"},
                ))
            else:
                findings.append(Finding(
                    kind="exposure",
                    source="github_code_search",
                    title="GitHub mention: " + repo_full,
                    url=html_url,
                    snippet="found in " + file_path + " (" + repo_full + ")",
                    evidence="body_named",
                    tier=3,
                    data={"class": "exposure", "value": "GitHub code mention: " + repo_full,
                          "field": "history"},
                ))

    # For email seeds: also search commit history
    if is_email:
        try:
            cdata = await client.get_json(_COMMIT_API,
                params={"q": f"author-email:{seed}", "per_page": "5"},
                headers={"Accept": "application/vnd.github.cloak-preview",
                         "User-Agent": "thousand-eyes/1.0"},
                timeout=10.0)
        except Exception as exc:
            errors.append("commit search: " + describe(exc)[:60])
            cdata = None

        if cdata and isinstance(cdata.get("items"), list):
            for c in cdata["items"][:5]:
                repo = (c.get("repository") or {})
                repo_name = repo.get("full_name", "")
                commit_url = c.get("html_url") or ""
                commit = c.get("commit") or {}
                author = commit.get("author") or {}
                name = author.get("name") or ""
                date = author.get("date") or ""
                if repo_name:
                    findings.append(Finding(
                        kind="identity",
                        source="github_code_search",
                        title="GitHub commit by " + (name or seed),
                        url=commit_url,
                        snippet="commit by " + seed + " in " + repo_name + " (" + date[:10] + ")",
                        evidence="email_keyed",
                        tier=1,
                        data={"class": "name", "value": name, "field": "full_name"} if name else
                             {"class": "exposure", "value": "GitHub commit: " + repo_name,
                              "field": "history"},
                    ))

    if not findings and errors:
        return ModuleResult(error="github_code_search: " + "; ".join(errors[:2]))
    return ModuleResult(findings=findings,
                       error="; ".join(errors[:2]) if errors else None)
