"""GitHub/GitLab/Bitbucket/Codeberg deep intelligence — 15 arms.

Covers deeper platform-specific JSON APIs for version control sites:
  GitHub orgs, gists, starred repos via API (keyless)
  GitLab JSON API (keyless) → real name + bio + location
  Bitbucket JSON API (keyless) → display_name + location
  Codeberg (Gitea) API → full_name + followers + public_repos
  SourceHut, Gitea, Forgejo, Launchpad, Phabricator, Azure DevOps,
  JetBrains Space, GitKraken profile pages
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. GitHub contribution graph
# ---------------------------------------------------------------------------
async def github_contributions_graph(client: Client, seed: str) -> ModuleResult:
    """GitHub contribution graph — total contributions from meta description."""
    h = _h(seed)
    try:
        r = await client.get(f"https://github.com/{h}", headers={**_UA, "Accept": "text/html"})
        if r.status_code != 200:
            return ModuleResult()
        html = r.text
        m = re.search(r"(\d[\d,]+)\s+contribution", html, re.I)
        count_str = m.group(1).replace(",", "") if m else ""
        if not count_str:
            return ModuleResult()
        url = f"https://github.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="signal", source="github_contributions_graph",
            title=f"GitHub contributions: {count_str}",
            url=url, snippet=f"GitHub user {h} has {count_str} contributions",
            evidence="profile_page", tier=2,
            data={"class": "metric", "platform": "github", "value": h,
                  "contributions": int(count_str)},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. GitHub organizations
# ---------------------------------------------------------------------------
async def github_orgs_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub organizations — JSON API: orgs the user belongs to."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://api.github.com/users/{h}/orgs",
            headers={**_UA, "Accept": "application/vnd.github.v3+json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        orgs = r.json() or []
        if not orgs:
            return ModuleResult()
        findings: list[Finding] = []
        for org in orgs[:5]:
            login = org.get("login") or ""
            desc = org.get("description") or ""
            if not login:
                continue
            findings.append(Finding(
                kind="signal", source="github_orgs_intel",
                title=f"GitHub org: {login}",
                url=f"https://github.com/{login}",
                snippet=f"{h} is a member of GitHub org {login}" + (f": {desc[:60]}" if desc else ""),
                evidence="api_response", tier=2,
                data={"class": "affiliation", "platform": "github",
                      "value": h, "org": login, "description": desc},
            ))
        return ModuleResult(findings=findings) if findings else ModuleResult()
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. GitHub starred repos
# ---------------------------------------------------------------------------
async def github_starred_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub starred repos — first 5 via API."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://api.github.com/users/{h}/starred?per_page=5",
            headers={**_UA, "Accept": "application/vnd.github.v3+json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        repos = r.json() or []
        if not repos:
            return ModuleResult()
        names = [rp.get("full_name", "") for rp in repos[:5] if rp.get("full_name")]
        snippet = f"GitHub starred by {h}: " + ", ".join(names[:5])
        return ModuleResult(findings=[Finding(
            kind="signal", source="github_starred_intel",
            title=f"GitHub starred repos: {len(repos)} sampled",
            url=f"https://github.com/{h}?tab=stars",
            snippet=snippet,
            evidence="api_response", tier=3,
            data={"class": "interest", "platform": "github", "value": h,
                  "starred": names},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. GitHub gists
# ---------------------------------------------------------------------------
async def github_gists_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub gists — count via API."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://api.github.com/users/{h}/gists?per_page=5",
            headers={**_UA, "Accept": "application/vnd.github.v3+json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        gists = r.json() or []
        if not gists:
            return ModuleResult()
        descs = [g.get("description", "") or "" for g in gists[:5]]
        snippet = f"GitHub gists by {h} ({len(gists)} loaded): " + "; ".join(d[:40] for d in descs if d)[:120]
        return ModuleResult(findings=[Finding(
            kind="signal", source="github_gists_intel",
            title=f"GitHub gists: {len(gists)}",
            url=f"https://gist.github.com/{h}",
            snippet=snippet,
            evidence="api_response", tier=3,
            data={"class": "content", "platform": "github", "value": h,
                  "gist_count": len(gists)},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. GitLab deep profile (JSON API)
# ---------------------------------------------------------------------------
async def gitlab_deep_intel(client: Client, seed: str) -> ModuleResult:
    """GitLab profile JSON API — real name, bio, location, website."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://gitlab.com/api/v4/users?username={h}",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        users = r.json() or []
        if not users:
            return ModuleResult()
        user = users[0]
        username = user.get("username") or h
        name = user.get("name") or ""
        bio = user.get("bio") or ""
        location = user.get("location") or ""
        website = user.get("website_url") or ""
        url = user.get("web_url") or f"https://gitlab.com/{username}"
        snippet = f"GitLab: {username}"
        if name:
            snippet += f" ({name})"
        if location:
            snippet += f" — {location}"
        if bio:
            snippet += f" / {bio[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="gitlab_deep_intel",
            title=f"GitLab: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gitlab", "value": h,
                  "url": url, "display_name": username, "real_name": name,
                  "bio": bio, "location": location, "website": website},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. Bitbucket profile (JSON API)
# ---------------------------------------------------------------------------
async def bitbucket_intel(client: Client, seed: str) -> ModuleResult:
    """Bitbucket profile JSON API — display_name, location, website."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://api.bitbucket.org/2.0/users/{h}",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        display_name = d.get("display_name") or h
        username = d.get("nickname") or h
        website = d.get("website") or ""
        location = d.get("location") or ""
        url = d.get("links", {}).get("html", {}).get("href") or f"https://bitbucket.org/{h}"
        snippet = f"Bitbucket: {display_name}"
        if location:
            snippet += f" — {location}"
        if website:
            snippet += f" / {website}"
        return ModuleResult(findings=[Finding(
            kind="account", source="bitbucket_intel",
            title=f"Bitbucket: {display_name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bitbucket", "value": h,
                  "url": url, "display_name": username, "real_name": display_name,
                  "location": location, "website": website},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. SourceHut profile
# ---------------------------------------------------------------------------
async def sourcehut_intel(client: Client, seed: str) -> ModuleResult:
    """SourceHut profile page — og:title."""
    h = _h(seed)
    try:
        r = await client.get(f"https://sr.ht/~{h}/", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, "— sourcehut", "~ sourcehut", "sourcehut").strip("~").strip()
        if not name:
            return ModuleResult()
        url = f"https://sr.ht/~{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="sourcehut_intel",
            title=f"SourceHut: {name}",
            url=url, snippet=f"SourceHut profile: {name}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "sourcehut", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. Codeberg (Gitea-based) JSON API
# ---------------------------------------------------------------------------
async def codeberg_intel(client: Client, seed: str) -> ModuleResult:
    """Codeberg JSON API — login, full_name, location, website, followers, repos."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://codeberg.org/api/v1/users/{h}",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        login = d.get("login") or h
        full_name = d.get("full_name") or ""
        location = d.get("location") or ""
        website = d.get("website") or ""
        followers = d.get("followers_count") or d.get("followers") or 0
        repos = d.get("public_repos") or 0
        url = d.get("html_url") or f"https://codeberg.org/{login}"
        snippet = f"Codeberg: {login}"
        if full_name:
            snippet += f" ({full_name})"
        if location:
            snippet += f" — {location}"
        if followers:
            snippet += f", {followers} followers, {repos} repos"
        return ModuleResult(findings=[Finding(
            kind="account", source="codeberg_intel",
            title=f"Codeberg: {full_name or login}",
            url=url, snippet=snippet,
            evidence="api_response", tier=1,
            data={"class": "account", "platform": "codeberg", "value": h,
                  "url": url, "display_name": login, "real_name": full_name,
                  "location": location, "website": website,
                  "followers": followers, "repos": repos},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. Gitea.com JSON API
# ---------------------------------------------------------------------------
async def gitea_intel(client: Client, seed: str) -> ModuleResult:
    """Gitea.com JSON API — login, full_name, location, followers."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://gitea.com/api/v1/users/{h}",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        login = d.get("login") or h
        full_name = d.get("full_name") or ""
        location = d.get("location") or ""
        followers = d.get("followers_count") or d.get("followers") or 0
        url = d.get("html_url") or f"https://gitea.com/{login}"
        snippet = f"Gitea: {login}"
        if full_name:
            snippet += f" ({full_name})"
        if location:
            snippet += f" — {location}"
        return ModuleResult(findings=[Finding(
            kind="account", source="gitea_intel",
            title=f"Gitea.com: {full_name or login}",
            url=url, snippet=snippet,
            evidence="api_response", tier=2,
            data={"class": "account", "platform": "gitea", "value": h,
                  "url": url, "display_name": login, "real_name": full_name,
                  "location": location, "followers": followers},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. Forgejo (via Codeberg repos API)
# ---------------------------------------------------------------------------
async def forgejo_intel(client: Client, seed: str) -> ModuleResult:
    """Forgejo: Codeberg repos count — Forgejo-based platform repo listing."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://codeberg.org/api/v1/users/{h}/repos?limit=5",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        repos = r.json() or []
        if not repos:
            return ModuleResult()
        names = [rp.get("name", "") for rp in repos[:5] if rp.get("name")]
        url = f"https://codeberg.org/{h}"
        return ModuleResult(findings=[Finding(
            kind="signal", source="forgejo_intel",
            title=f"Forgejo/Codeberg repos: {len(repos)} found",
            url=url,
            snippet=f"Forgejo repos for {h}: " + ", ".join(names[:5]),
            evidence="api_response", tier=3,
            data={"class": "content", "platform": "forgejo", "value": h,
                  "url": url, "repos": names},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. Launchpad (Ubuntu)
# ---------------------------------------------------------------------------
async def launchpad_intel(client: Client, seed: str) -> ModuleResult:
    """Launchpad Ubuntu profile JSON — display_name, description, karma."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://api.launchpad.net/1.0/~{h}",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        display_name = d.get("display_name") or h
        description = d.get("description") or ""
        karma = d.get("karma") or 0
        url = d.get("web_link") or f"https://launchpad.net/~{h}"
        snippet = f"Launchpad: {display_name}"
        if karma:
            snippet += f" — karma {karma}"
        if description:
            snippet += f" / {description[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="launchpad_intel",
            title=f"Launchpad: {display_name}",
            url=url, snippet=snippet,
            evidence="api_response", tier=2,
            data={"class": "account", "platform": "launchpad", "value": h,
                  "url": url, "display_name": display_name,
                  "karma": karma, "description": description},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. Phabricator
# ---------------------------------------------------------------------------
async def phabricator_intel(client: Client, seed: str) -> ModuleResult:
    """Phabricator public profile page — og:title."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://secure.phabricator.com/p/{h}/",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, "| Phabricator", "- Phabricator").strip()
        if not name or name.lower() == "phabricator":
            return ModuleResult()
        url = f"https://secure.phabricator.com/p/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="phabricator_intel",
            title=f"Phabricator: {name}",
            url=url, snippet=f"Phabricator profile: {name}",
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "phabricator", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. GitKraken profile
# ---------------------------------------------------------------------------
async def gitkraken_intel(client: Client, seed: str) -> ModuleResult:
    """GitKraken profile page — og:title."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://app.gitkraken.com/{h}",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, "| GitKraken", "- GitKraken", "GitKraken").strip()
        if not name:
            return ModuleResult()
        url = f"https://app.gitkraken.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="gitkraken_intel",
            title=f"GitKraken: {name}",
            url=url, snippet=f"GitKraken profile: {name}",
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "gitkraken", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. Azure DevOps
# ---------------------------------------------------------------------------
async def azure_devops_intel(client: Client, seed: str) -> ModuleResult:
    """Azure DevOps profile — og:title."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://dev.azure.com/{h}",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, "| Microsoft Azure DevOps", "Azure DevOps").strip()
        if not name or name.lower() in ("", "azure devops"):
            return ModuleResult()
        url = f"https://dev.azure.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="azure_devops_intel",
            title=f"Azure DevOps: {name}",
            url=url, snippet=f"Azure DevOps organization: {name}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "azure_devops", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. JetBrains Space
# ---------------------------------------------------------------------------
async def jetbrains_space_intel(client: Client, seed: str) -> ModuleResult:
    """JetBrains Space profile page — og:title."""
    h = _h(seed)
    try:
        r = await client.get(
            f"https://jetbrains.team/{h}",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, "| JetBrains Space", "JetBrains Space", "Space").strip()
        if not name:
            return ModuleResult()
        url = f"https://jetbrains.team/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="jetbrains_space_intel",
            title=f"JetBrains Space: {name}",
            url=url, snippet=f"JetBrains Space profile: {name}",
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "jetbrains_space", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()
