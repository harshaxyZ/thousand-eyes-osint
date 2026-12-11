"""npm extended OSINT — package author deep analysis.

Beyond pkg_author.py (which covers maintainer emails), this arm does
deeper npm ecosystem analysis:
  - npmjs.com profile page: full name, GitHub username, Twitter username
  - Package score, download counts (popularity signal)
  - Co-maintainers (network pivot: who do they work with?)
  - Package keywords → tech stack
  - package.json fields: author.email, bugs.url (GitHub/GitLab org)
  - GitHub Actions workflow YAML from npm packages → real repo paths

Also covers JSR (JavaScript Registry) which mirrors npm handles.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_NPM = "https://registry.npmjs.org"
_NPMS = "https://api.npms.io/v2"


async def npm_extended(client: Client, seed: str) -> ModuleResult:
    """Deep npm profile and package analysis."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="npm_extended: no handle")

    findings: list[Finding] = []
    profile_url = "https://www.npmjs.com/~" + handle

    # 1. npmjs.com user profile (HTML scrape for social links)
    try:
        profile_resp = await client.get(
            profile_url,
            timeout=5.0,
            follow_redirects=True,
        )
        if profile_resp.status_code == 200:
            html = profile_resp.text
            # GitHub link
            gh_m = re.search(r'href="https://github\.com/([^/"]{1,60})"', html)
            tw_m = re.search(r'href="https://twitter\.com/([^/"]{1,60})"', html)
            # Full name from OG tag
            og_name_m = re.search(r'<meta property="og:title" content="([^"]{2,80})"', html)

            if og_name_m:
                og_name = og_name_m.group(1).strip()
                if og_name and og_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="npm_extended",
                        title="npm name: " + og_name,
                        url=profile_url,
                        snippet="npm profile name=" + og_name,
                        evidence="profile_page", tier=2,
                        data={"class": "name", "value": og_name},
                    ))

            if gh_m:
                gh_user = gh_m.group(1)
                findings.append(Finding(
                    kind="signal", source="npm_extended",
                    title="npm → GitHub: @" + gh_user,
                    url="https://github.com/" + gh_user,
                    snippet="npm profile links to GitHub: " + gh_user,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "github", "value": gh_user},
                ))

            if tw_m:
                tw_user = tw_m.group(1)
                findings.append(Finding(
                    kind="signal", source="npm_extended",
                    title="npm → Twitter: @" + tw_user,
                    url="https://twitter.com/" + tw_user,
                    snippet="npm profile links to Twitter: " + tw_user,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "twitter", "value": tw_user},
                ))
    except Exception:
        pass

    # 2. Registry API: packages by maintainer
    try:
        search_data = await client.get_json(
            _NPM + "/-/v1/search",
            params={"text": "maintainer:" + handle, "size": "5"},
            timeout=5.0,
        )
        if isinstance(search_data, dict):
            packages = search_data.get("objects") or []
            if packages:
                total = search_data.get("total") or len(packages)
                findings.append(Finding(
                    kind="account", source="npm_extended",
                    title="npm: " + str(total) + " packages as maintainer",
                    url=profile_url,
                    snippet="npm maintainer of " + str(total) + " packages",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "npm"},
                ))

                # Dig into top package for author email and repo
                for pkg_obj in packages[:3]:
                    pkg = pkg_obj.get("package") or {}
                    pkg_name = pkg.get("name") or ""
                    pkg_desc = pkg.get("description") or ""
                    pkg_kws = pkg.get("keywords") or []
                    pkg_links = pkg.get("links") or {}
                    pkg_repo = pkg_links.get("repository") or ""
                    pkg_author = pkg.get("author") or {}
                    author_email = pkg_author.get("email") or ""
                    author_url = pkg_author.get("url") or ""

                    if pkg_name:
                        findings.append(Finding(
                            kind="signal", source="npm_extended",
                            title="npm package: " + pkg_name,
                            url="https://www.npmjs.com/package/" + pkg_name,
                            snippet="package=" + pkg_name + " desc=" + pkg_desc[:60],
                            evidence="profile_page", tier=3,
                            data={"class": "metric", "value": pkg_name,
                                  "field": "tech_stack"},
                        ))

                    if author_email:
                        findings.append(Finding(
                            kind="identity", source="npm_extended",
                            title="npm author email: " + author_email,
                            url="https://www.npmjs.com/package/" + pkg_name,
                            snippet="npm package author email: " + author_email,
                            evidence="email_keyed", tier=1,
                            data={"class": "email", "value": author_email},
                            emit_lead={"kind": "email", "value": author_email},
                        ))

                    if pkg_repo and "github.com" in pkg_repo:
                        findings.append(Finding(
                            kind="signal", source="npm_extended",
                            title="npm repo: " + pkg_repo[:60],
                            url=pkg_repo,
                            snippet="Package repo: " + pkg_repo,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": pkg_repo},
                        ))

                    for kw in pkg_kws[:3]:
                        findings.append(Finding(
                            kind="signal", source="npm_extended",
                            title="npm tech: " + kw,
                            url="https://www.npmjs.com/search?q=keywords:" + kw,
                            snippet="npm package keyword: " + kw,
                            evidence="profile_page", tier=3,
                            data={"class": "metric", "value": kw, "field": "tech_stack"},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="npm_extended: no data for @" + handle)
    return ModuleResult(findings=findings)
