"""Email -> developer identity, via public commit metadata.

A commit is a signed claim that an address belongs to the person who pushed it.
GitHub's commit search indexes author emails, so one address can yield the
account, the display name and the repositories - which is exactly the pivot a
normal footprint audit is missing (identity, not more URLs).
"""

from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult

SEARCH = "https://api.github.com/search/commits"


async def github_commits(client: Client, seed: str) -> ModuleResult:
    if "@" not in seed:
        return ModuleResult(skipped="github_commits: email seed only")
    try:
        resp = await client.get(
            SEARCH,
            params={"q": "author-email:" + seed, "per_page": 20},
            headers={"Accept": "application/vnd.github.cloak-preview+json"},
            timeout=25.0,
        )
    except Exception as exc:
        return ModuleResult(error="github_commits: " + describe(exc))
    if resp.status_code == 403:
        return ModuleResult(error="github_commits: rate limited (60/hr unauthenticated)")
    if resp.status_code != 200:
        return ModuleResult(error="github_commits: status " + str(resp.status_code))
    try:
        items = (resp.json() or {}).get("items") or []
    except Exception:
        return ModuleResult(error="github_commits: non-JSON response")
    if not items:
        return ModuleResult()

    out: list[Finding] = []
    seen_logins, seen_names = set(), set()
    for it in items:
        commit_author = ((it.get("commit") or {}).get("author") or {})
        name = str(commit_author.get("name") or "").strip()
        login = str((it.get("author") or {}).get("login") or "").strip()
        repo = str(((it.get("repository") or {}).get("full_name")) or "").strip()
        if login and login not in seen_logins:
            seen_logins.add(login)
            out.append(Finding(
                kind="account", source="github_commits",
                title="github.com/" + login, url="https://github.com/" + login,
                snippet="commit author-email matches this address (repo " + repo[:40] + ")",
                evidence="pgp_uid", tier=2,
                data={"platform": "github", "constellation": ["github_commits"]}))
        if name and 2 <= len(name) <= 60 and name.lower() not in seen_names:
            seen_names.add(name.lower())
            out.append(Finding(
                kind="identity", source="github_commits", title="commit author name",
                url="https://github.com/search?q=author-email%3A" + seed + "&type=commits",
                snippet='commit.author.name="' + name + '"',
                evidence="pgp_uid", tier=1, data={"value": name, "class": "name"}))
        if len(out) >= 12:
            break
    repos = sorted({str((it.get("repository") or {}).get("full_name") or "") for it in items} - {""})
    if repos:
        out.append(Finding(
            kind="signal", source="github_commits", title="repositories this address has committed to",
            url="https://github.com/search?q=author-email%3A" + seed + "&type=commits",
            snippet=", ".join(repos[:6])[:200], tier=2, data={"class": "activity"}))
    return ModuleResult(findings=out, checked=max(1, len(items)))
