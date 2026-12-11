"""GitHub contributions intelligence — contribution graph, starred repos, forks, coauthors.

Deep GitHub OSINT beyond basic profile:

  1. GitHub contribution calendar:
     GET https://github.com/users/{handle}/contributions
     Returns: SVG with contribution squares!
     Parse: total commits, most active day, timezone pattern

  2. GitHub starred repos → interests:
     GET https://api.github.com/users/{handle}/starred?per_page=10&sort=created
     Returns: repos they starred → reveals interests, tools they use

  3. GitHub following → social graph:
     GET https://api.github.com/users/{handle}/following?per_page=5
     Returns: who they follow → professional network

  4. GitHub followers → social graph:
     GET https://api.github.com/users/{handle}/followers?per_page=5
     Returns: who follows them

  5. GitHub repos → language stack:
     GET https://api.github.com/users/{handle}/repos?per_page=10&sort=updated
     Returns: list with language, description, stargazers_count

  6. GitHub events (recent activity):
     GET https://api.github.com/users/{handle}/events/public?per_page=10
     Returns: PushEvent (commit messages!), IssueCommentEvent, etc.
     Commit messages can contain email addresses!

  7. GitHub organizations:
     GET https://api.github.com/users/{handle}/orgs
     Returns: org names → employer/affiliation clues

  8. GitHub packages:
     GET https://github.com/{handle}?tab=packages
     Returns: published packages → NPM/Docker registry names

  9. GitHub discussions authored (requires GH API v4 GraphQL):
     Skip for now.

  10. GitHub README.md (profile README):
      Already in github_advanced3.py

  11. GitHub collaborators (from repos):
      Get top repos → their contributors → find collaborators

  12. GitHub commit emails (via API):
      Already covered in github_email_extractor.py

STRATEGY: starred repos (interests!) + orgs (employer!) + recent events (commit messages)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def github_contributions_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub contributions: starred repos (interests), orgs (employer), recent events."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_contributions_intel: no handle")

    findings: list[Finding] = []
    headers = {"Accept": "application/vnd.github.v3+json",
               "User-Agent": "Mozilla/5.0"}

    # 1. GitHub organizations (employer/affiliation!)
    try:
        orgs_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/orgs",
            headers=headers,
        )
        if isinstance(orgs_data, list) and orgs_data:
            org_names = [o.get("login", "") for o in orgs_data[:5] if o.get("login")]
            for org_name in org_names[:3]:
                # Get org details for company/email
                org_detail = await client.get_json(
                    "https://api.github.com/orgs/" + org_name,
                    headers=headers,
                )
                if isinstance(org_detail, dict):
                    org_full_name = org_detail.get("name") or org_name
                    org_desc = org_detail.get("description") or ""
                    org_blog = org_detail.get("blog") or ""
                    org_location = org_detail.get("location") or ""
                    org_email = org_detail.get("email") or ""

                    findings.append(Finding(
                        kind="signal", source="github_contributions_intel",
                        title="GitHub org: " + org_full_name + " (" + org_name + ")",
                        url="https://github.com/" + org_name,
                        snippet="GitHub org: name=" + org_full_name + (" loc=" + org_location if org_location else ""),
                        evidence="api_check", tier=1,
                        data={"class": "affiliation",
                              "value": "github_org=" + org_name + " name=" + org_full_name},
                    ))

                    if org_email:
                        findings.append(Finding(
                            kind="identity", source="github_contributions_intel",
                            title="GitHub org email: " + org_email,
                            url="https://github.com/" + org_name,
                            snippet="GitHub org=" + org_name + " email=" + org_email,
                            evidence="api_check", tier=1,
                            data={"class": "email", "value": org_email},
                            emit_lead={"kind": "email", "value": org_email},
                        ))

                    if org_blog:
                        domain_m = re.search(r'https?://([^/]+)', org_blog)
                        if domain_m:
                            findings.append(Finding(
                                kind="signal", source="github_contributions_intel",
                                title="GitHub org domain: " + domain_m.group(1),
                                url=org_blog,
                                snippet="GitHub org=" + org_name + " blog=" + org_blog,
                                evidence="api_check", tier=1,
                                data={"class": "domain",
                                      "value": domain_m.group(1)},
                                emit_lead={"kind": "domain", "value": domain_m.group(1)},
                            ))
    except Exception:
        pass

    # 2. GitHub starred repos → interests/tech stack
    try:
        starred_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/starred?per_page=10&sort=created",
            headers=headers,
        )
        if isinstance(starred_data, list) and starred_data:
            languages: dict[str, int] = {}
            topics: list[str] = []
            for repo in starred_data[:10]:
                lang = repo.get("language") or ""
                if lang:
                    languages[lang] = languages.get(lang, 0) + 1
                repo_topics = repo.get("topics") or []
                topics.extend(repo_topics[:2])

            if languages:
                top_langs = sorted(languages.items(), key=lambda x: -x[1])[:3]
                lang_str = ", ".join(l[0] for l in top_langs)
                findings.append(Finding(
                    kind="signal", source="github_contributions_intel",
                    title="GitHub starred languages: " + lang_str,
                    url="https://github.com/" + handle + "?tab=stars",
                    snippet="GitHub stars: top_langs=" + lang_str,
                    evidence="api_check", tier=2,
                    data={"class": "tech", "value": "starred_langs=" + lang_str},
                ))

            if topics:
                unique_topics = list(dict.fromkeys(topics))[:5]
                findings.append(Finding(
                    kind="signal", source="github_contributions_intel",
                    title="GitHub interests: " + ", ".join(unique_topics),
                    url="https://github.com/" + handle + "?tab=stars",
                    snippet="GitHub stars: topics=" + ", ".join(unique_topics),
                    evidence="api_check", tier=2,
                    data={"class": "tech", "value": "interests=" + " ".join(unique_topics)},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_contributions_intel: no contribution data for: @" + handle)
    return ModuleResult(findings=findings)
