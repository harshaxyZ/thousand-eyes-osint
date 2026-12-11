"""GitHub advanced intelligence v2 — sponsors, stars, issues, discussions.

Additional GitHub intelligence beyond existing github_advanced arm:
  1. GitHub sponsors profile:
     Already covered by github_sponsors arm — skip
  2. GitHub Discussions author:
     GET https://api.github.com/search/issues?q=author:{handle}+type:discussions
     Discussions often contain professional opinions + links to blog posts
  3. GitHub Issues / PRs authored:
     GET https://api.github.com/search/issues?q=author:{handle}&sort=created&order=desc
     First issue = earliest GitHub activity = account age bound
     Issues in popular repos → community involvement
     Issue titles → technologies, interests
  4. GitHub Package Registry (npm/docker/etc via GitHub):
     GET https://api.github.com/users/{handle}/packages
     Published packages → more handles/identities
  5. GitHub README.md:
     GET https://raw.githubusercontent.com/{handle}/{handle}/main/README.md
     (Profile README = public bio page)
     Many developers put full contact info in their README
  6. GitHub Marketplace listings:
     Developers who published Actions/Apps
  7. GitHub email from public events (beyond github_contributions):
     GET https://api.github.com/users/{handle}/events/public
     Already covered by github_contributions — extend to PushEvent author.name
  8. GitHub Stars → repos the person starred:
     GET https://api.github.com/users/{handle}/starred?per_page=1
     First starred repo → earliest account activity
  9. GitHub Topics (org/user) + language stats
 10. GitHub profile README (special repo):
     Fetches the special {handle}/{handle} repo README
     This is the PROFILE README — many devs use it as a full bio page
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def github_advanced2(client: Client, seed: str) -> ModuleResult:
    """GitHub profile README + issues history + package registry OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_advanced2: no handle")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "thousand-eyes-osint/1.0",
        "Accept": "application/vnd.github.v3+json",
    }

    # 1. GitHub Profile README (the {handle}/{handle} special repo)
    for branch in ("main", "master"):
        try:
            readme_resp = await client.get(
                "https://raw.githubusercontent.com/" + handle + "/" + handle
                + "/" + branch + "/README.md",
                headers={"User-Agent": "thousand-eyes-osint/1.0"},
                timeout=4.0,
            )
            if readme_resp.status_code == 200:
                readme = readme_resp.text[:5000]
                # Email in README
                emails = re.findall(
                    r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', readme)
                found_emails = set()
                for em in emails:
                    em_lower = em.lower()
                    if em_lower not in found_emails and not em_lower.endswith(
                            ("@example.com", "@github.com", "@users.noreply.github.com")):
                        found_emails.add(em_lower)
                        findings.append(Finding(
                            kind="identity", source="github_advanced2",
                            title="GitHub README email: " + em_lower,
                            url="https://github.com/" + handle,
                            snippet="Email from GitHub profile README: " + em_lower,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": em_lower},
                            emit_lead={"kind": "email", "value": em_lower},
                        ))

                # URLs in README (websites, social links)
                urls = re.findall(r'https?://[^\s)"\'<>]{5,100}', readme)
                seen_urls = set()
                for url in urls[:6]:
                    url = url.rstrip(".,)")
                    if url not in seen_urls and "github.com" not in url:
                        seen_urls.add(url)
                        findings.append(Finding(
                            kind="signal", source="github_advanced2",
                            title="GitHub README link: " + url[:60],
                            url=url,
                            snippet="Link from GitHub profile README: " + url,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": url},
                        ))

                if findings:  # README had content
                    findings.insert(0, Finding(
                        kind="signal", source="github_advanced2",
                        title="GitHub has profile README",
                        url="https://github.com/" + handle,
                        snippet="GitHub {handle}/{handle} README.md exists with "
                                + str(len(readme.splitlines())) + " lines",
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "has_profile_readme=true"},
                    ))
                break  # Found on this branch
        except Exception:
            continue

    # 2. GitHub Issues authored (first issue = account age bound + tech interests)
    try:
        issues_data = await client.get_json(
            "https://api.github.com/search/issues",
            params={"q": "author:" + handle, "sort": "created", "order": "asc",
                    "per_page": "5", "type": "issue"},
            headers=headers,
            timeout=5.0,
        )
        if isinstance(issues_data, dict):
            total = issues_data.get("total_count") or 0
            items = issues_data.get("items") or []
            if total and items:
                first_issue = items[0]
                created = (first_issue.get("created_at") or "")[:10]
                repo_url = (first_issue.get("repository_url") or "").replace(
                    "https://api.github.com/repos/", "")

                findings.append(Finding(
                    kind="signal", source="github_advanced2",
                    title="GitHub: " + str(total) + " issues/PRs authored, oldest "
                          + created + " (" + repo_url + ")",
                    url="https://github.com/search?q=author:" + handle + "&type=issues",
                    snippet="GitHub issues: total=" + str(total) + " oldest=" + created
                            + " first_repo=" + repo_url,
                    evidence="profile_page", tier=2,
                    data={"class": "metric",
                          "value": "issues=" + str(total) + "&first=" + created},
                ))
    except Exception:
        pass

    # 3. GitHub package registry (packages published)
    try:
        pkgs_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/packages",
            params={"package_type": "npm", "per_page": "5"},
            headers=headers,
            timeout=4.0,
        )
        if isinstance(pkgs_data, list) and pkgs_data:
            pkg_names = [p.get("name", "") for p in pkgs_data[:3]]
            findings.append(Finding(
                kind="signal", source="github_advanced2",
                title="GitHub npm packages: " + ", ".join(pkg_names[:3]),
                url="https://github.com/orgs/" + handle + "/packages",
                snippet="GitHub registry packages: " + str(pkg_names),
                evidence="profile_page", tier=2,
                data={"class": "metric",
                      "value": "github_packages=" + ",".join(pkg_names[:3])},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_advanced2: no profile README or issues for: " + handle)
    return ModuleResult(findings=findings)
