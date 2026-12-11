"""GitHub ecosystem deep intelligence â€” sponsors, packages, funding, CI.

GitHub reveals much more than just code:

  1. GitHub Sponsors (is person monetizing open source?):
     GET https://github.com/{handle} â†’ sponsors badge in HTML
     GET https://api.github.com/users/{handle}/sponsors  (beta, may need auth)
     But: sponsors link visible in profile HTML
     Also: sponsors-only content in repos

  2. GitHub Packages registry:
     GET https://api.github.com/users/{handle}/packages
     Returns: published packages (name, version, downloads!)
     This is similar to npm but GitHub-native

  3. GitHub funding.yml (FUNDING.yml):
     In repo: .github/FUNDING.yml
     Contains: github, patreon, open_collective, ko_fi, tidelift,
               community_bridge, liberapay, issuehunt, otechie, custom URLs
     GET https://raw.githubusercontent.com/{handle}/{repo}/main/.github/FUNDING.yml
     This reveals ALL payment links!

  4. GitHub profile README (special repo {handle}/{handle}):
     GET https://raw.githubusercontent.com/{handle}/{handle}/main/README.md
     Often contains: email, socials, tech stack, work status

  5. GitHub discussions:
     If user has discussions enabled in repos
     Reveals communication style, tech expertise

  6. GitHub Stars milestones:
     Trending repos â†’ reveals what's popular in their ecosystem

  7. GitHub Copilot trust:
     Not publicly accessible

  8. Secret Gists:
     Not enumerable without auth

  9. GitHub education/student pack:
     Not publicly accessible

  10. GitHub archive contributions:
      GET https://github-contributions-api.jogruber.de/v4/{handle}
      Returns: contribution history with dates
      Reveals: when active, vacation periods, work schedule

  11. Social proof widgets:
      GET https://api.github.com/users/{handle}/repos?sort=stars&per_page=5
      Highest starred repos â†’ expertise areas

  12. GitHub collaborators on repos:
      GET https://api.github.com/repos/{handle}/{repo}/collaborators
      (might require auth but public repos show public collaborators)
"""
from __future__ import annotations

import re

import yaml  # noqa: F401 â€” only imported if pyyaml is installed, skip gracefully

from ..http import Client
from ..models import Finding, ModuleResult


FUNDING_KEYS = {
    "github": "GitHub Sponsors",
    "patreon": "Patreon",
    "open_collective": "Open Collective",
    "ko_fi": "Ko-fi",
    "tidelift": "Tidelift",
    "liberapay": "Liberapay",
    "issuehunt": "IssueHunt",
    "custom": "Custom funding",
}


async def github_ecosystem(client: Client, seed: str) -> ModuleResult:
    """GitHub ecosystem: FUNDING.yml, profile README, packages, contribution graph."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_ecosystem: no handle")

    findings: list[Finding] = []

    # 1. Get user repos to find FUNDING.yml
    try:
        repos_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/repos",
            params={"sort": "pushed", "per_page": "10", "type": "owner"},
        )
        if isinstance(repos_data, list):
            # Try FUNDING.yml in top repos
            for repo in repos_data[:3]:
                repo_name = repo.get("name") or ""
                if not repo_name:
                    continue

                # Try .github/FUNDING.yml on main branch only
                for branch in ("main",):
                    try:
                        funding_resp = await client.get(
                            "https://raw.githubusercontent.com/" + handle + "/"
                            + repo_name + "/" + branch + "/.github/FUNDING.yml",
                        )
                        if funding_resp.status_code == 200 and funding_resp.text:
                            text = funding_resp.text.strip()
                            # Parse simple YAML manually (avoid dependency)
                            for key, platform in FUNDING_KEYS.items():
                                # Look for "key: value" pattern
                                m = re.search(r'^' + key + r':\s*([^\n\[]{2,60})',
                                              text, re.MULTILINE | re.IGNORECASE)
                                if m:
                                    value = m.group(1).strip().strip('"\'')
                                    if value and value.lower() not in ("null", "false", "~"):
                                        url = value
                                        if key == "github":
                                            url = "https://github.com/sponsors/" + value
                                        elif key == "ko_fi":
                                            url = "https://ko-fi.com/" + value
                                        elif key == "patreon":
                                            url = "https://www.patreon.com/" + value

                                        findings.append(Finding(
                                            kind="signal", source="github_ecosystem",
                                            title="Funding: " + platform + " â†’ " + value[:40],
                                            url=url,
                                            snippet="FUNDING.yml: " + key + "=" + value[:40],
                                            evidence="api_check", tier=1,
                                            data={"class": "payment",
                                                  "value": platform + "=" + value[:40]},
                                        ))
                        if findings:
                            break
                    except Exception:
                        continue
                if findings:
                    break
    except Exception:
        pass

    # 2. GitHub profile README
    try:
        readme_resp = await client.get(
            "https://raw.githubusercontent.com/" + handle + "/" + handle + "/main/README.md",
        )
        if readme_resp.status_code == 200 and readme_resp.text:
            readme = readme_resp.text

            # Extract emails
            emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', readme)
            # Filter bot-like emails
            emails = [e for e in emails if not any(x in e.lower() for x in
                                                   ("noreply", "github.com", "example.com"))]

            if emails:
                for email in emails[:2]:
                    findings.append(Finding(
                        kind="identity", source="github_ecosystem",
                        title="GitHub README email: " + email,
                        url="https://github.com/" + handle,
                        snippet="Profile README contains: " + email,
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))

            # Extract social links from README
            social_patterns = [
                (r'twitter\.com/([A-Za-z0-9_]{3,20})', "twitter"),
                (r'linkedin\.com/in/([A-Za-z0-9_-]{3,40})', "linkedin"),
                (r'instagram\.com/([A-Za-z0-9_.]{3,30})', "instagram"),
                (r'bsky\.app/profile/([^\s"\']{3,60})', "bluesky"),
                (r'discord(?:\.com|\.gg)/(?:users/)?([A-Za-z0-9#._-]{3,30})', "discord"),
                (r'mastodon\.[a-z]+/@?([A-Za-z0-9_]{3,30})', "mastodon"),
            ]

            for pattern, platform in social_patterns:
                m = re.search(pattern, readme, re.IGNORECASE)
                if m:
                    link_val = m.group(1)
                    findings.append(Finding(
                        kind="signal", source="github_ecosystem",
                        title="GitHub README â†’ " + platform + ": " + link_val[:40],
                        url=m.group(0),
                        snippet="Profile README: " + platform + " = " + link_val,
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": platform, "value": link_val},
                    ))

            # Detect "currently working at" or "I work at"
            work_m = re.search(r'(?:work(?:ing)? at|employed (?:at|by)|[@]|part of team at)\s+([A-Z][A-Za-z0-9 &-]{3,40})',
                               readme)
            if work_m:
                employer = work_m.group(1).strip()
                findings.append(Finding(
                    kind="signal", source="github_ecosystem",
                    title="README employer mention: " + employer,
                    url="https://github.com/" + handle,
                    snippet="README: working at " + employer,
                    evidence="inferred", tier=2,
                    data={"class": "employer", "value": employer},
                ))
    except Exception:
        pass

    # 3. GitHub contribution graph via ghchart API
    try:
        contrib_data = await client.get_json(
            "https://github-contributions-api.jogruber.de/v4/" + handle,
            params={"y": "last"},
        )
        if isinstance(contrib_data, dict):
            total = contrib_data.get("total") or {}
            years = list(total.keys())
            if years:
                latest_year = str(max(int(y) for y in years if str(y).isdigit()))
                count = total.get(latest_year) or 0
                if count > 0:
                    # Find most active months
                    contributions = contrib_data.get("contributions") or []
                    if contributions:
                        # Group by month
                        monthly: dict[str, int] = {}
                        for entry in contributions:
                            if isinstance(entry, dict):
                                date = entry.get("date") or ""
                                c = entry.get("count") or 0
                                if date and len(date) >= 7:
                                    month = date[:7]
                                    monthly[month] = monthly.get(month, 0) + c

                        if monthly:
                            top_months = sorted(monthly.items(), key=lambda x: -x[1])[:3]

                    findings.append(Finding(
                        kind="signal", source="github_ecosystem",
                        title="GitHub contributions: " + str(count) + " in " + latest_year,
                        url="https://github.com/" + handle,
                        snippet="GitHub: " + str(count) + " contributions in " + latest_year
                                + (" top months: " + ", ".join(m[0] for m in top_months[:3]) if 'top_months' in dir() else ""),
                        evidence="api_check", tier=2,
                        data={"class": "timeline",
                              "value": "github_contributions_" + latest_year + "=" + str(count)},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_ecosystem: no ecosystem data for: " + handle)
    return ModuleResult(findings=findings)
