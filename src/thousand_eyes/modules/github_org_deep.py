"""GitHub organization deep intelligence — members, repos, tech stack.

A GitHub org is a cluster of people. If we know someone is a member:
  1. Find the org
  2. Extract all public members → pivot to their personal profiles
  3. Analyze org repos for technology, language, infrastructure

GitHub Org API (completely keyless for public data):
  GET https://api.github.com/users/{handle}/orgs
  Returns: list of public orgs the user is in

  GET https://api.github.com/orgs/{org}/members?per_page=10
  Returns: public members list

  GET https://api.github.com/orgs/{org}
  Returns: description, blog, email, location, public_repos, followers

  GET https://api.github.com/orgs/{org}/repos?sort=pushed&per_page=5
  Returns: top repos with language, description, topics

Org email → emit_lead for email pivot
Org blog URL → emit_lead for domain pivot
Org location → geo signal

The member graph:
  - If user is in org, their colleagues are in org too
  - Colleagues' profiles → emails, locations, shared projects
  - This is a social graph expansion!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def github_org_deep(client: Client, seed: str) -> ModuleResult:
    """GitHub org deep: member graph, org email, location, tech stack."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_org_deep: no handle")

    findings: list[Finding] = []

    # 1. Get user's public orgs
    try:
        orgs_data = await client.get_json(
            "https://api.github.com/users/" + handle + "/orgs",
            timeout=4.0,
        )
        if not isinstance(orgs_data, list) or not orgs_data:
            return ModuleResult(error="github_org_deep: no public orgs for: " + handle)
    except Exception:
        return ModuleResult(error="github_org_deep: GitHub API error")

    for org in orgs_data[:3]:
        org_login = org.get("login") or ""
        org_desc = org.get("description") or ""
        if not org_login:
            continue

        # 2. Get detailed org info
        try:
            org_detail = await client.get_json(
                "https://api.github.com/orgs/" + org_login,
                timeout=3.0,
            )
            if not isinstance(org_detail, dict):
                continue

            org_name = org_detail.get("name") or org_login
            org_email = (org_detail.get("email") or "").lower()
            org_blog = org_detail.get("blog") or ""
            org_location = org_detail.get("location") or ""
            org_public_repos = org_detail.get("public_repos") or 0
            org_members = org_detail.get("public_members_url") or ""
            org_description = org_detail.get("description") or org_desc

            findings.append(Finding(
                kind="signal", source="github_org_deep",
                title="GitHub org: " + org_name + " (" + org_login + ")"
                      + (" | " + org_location if org_location else ""),
                url="https://github.com/" + org_login,
                snippet="Org: name=" + org_name + " location=" + org_location
                        + " repos=" + str(org_public_repos),
                evidence="api_check", tier=1,
                data={"class": "employer", "value": org_name},
            ))

            if org_email:
                findings.append(Finding(
                    kind="identity", source="github_org_deep",
                    title="GitHub org email: " + org_email,
                    url="https://github.com/" + org_login,
                    snippet="GitHub org " + org_login + " email: " + org_email,
                    evidence="api_check", tier=1,
                    data={"class": "email", "value": org_email},
                    emit_lead={"kind": "email", "value": org_email},
                ))

            if org_blog:
                # Normalize blog URL
                blog_url = org_blog if org_blog.startswith("http") else "https://" + org_blog
                blog_domain_m = re.search(r'https?://([^/]+)', blog_url)
                blog_domain = blog_domain_m.group(1) if blog_domain_m else ""
                if blog_domain and "github.com" not in blog_domain:
                    findings.append(Finding(
                        kind="signal", source="github_org_deep",
                        title="GitHub org website: " + blog_url,
                        url=blog_url,
                        snippet="GitHub org " + org_login + " website: " + blog_url,
                        evidence="api_check", tier=1,
                        data={"class": "domain", "value": blog_domain},
                        emit_lead={"kind": "domain", "value": blog_domain},
                    ))

            # 3. Get some org members
            try:
                members = await client.get_json(
                    "https://api.github.com/orgs/" + org_login + "/members",
                    params={"per_page": "5"},
                    timeout=3.0,
                )
                if isinstance(members, list) and len(members) > 1:
                    member_logins = [m.get("login") or "" for m in members if m.get("login") != handle][:4]
                    if member_logins:
                        findings.append(Finding(
                            kind="signal", source="github_org_deep",
                            title="GitHub org members: " + ", ".join(member_logins[:3]) + " ...",
                            url="https://github.com/orgs/" + org_login + "/people",
                            snippet="Co-members in " + org_login + ": " + ", ".join(member_logins),
                            evidence="api_check", tier=2,
                            data={"class": "collaborators", "value": org_login},
                        ))
            except Exception:
                pass

            # 4. Top org repos → language/tech stack
            try:
                repos = await client.get_json(
                    "https://api.github.com/orgs/" + org_login + "/repos",
                    params={"sort": "pushed", "per_page": "5"},
                    timeout=3.0,
                )
                if isinstance(repos, list):
                    languages = [r.get("language") or "" for r in repos if r.get("language")]
                    topics = []
                    for r in repos:
                        topics.extend(r.get("topics") or [])

                    if languages:
                        lang_counts = {}
                        for l in languages:
                            lang_counts[l] = lang_counts.get(l, 0) + 1
                        top_langs = sorted(lang_counts, key=lambda k: -lang_counts[k])[:3]
                        findings.append(Finding(
                            kind="signal", source="github_org_deep",
                            title="Org tech stack: " + ", ".join(top_langs),
                            url="https://github.com/" + org_login,
                            snippet="GitHub org " + org_login + " languages: " + ", ".join(top_langs),
                            evidence="api_check", tier=2,
                            data={"class": "infrastructure", "value": ",".join(top_langs)},
                        ))
            except Exception:
                pass

        except Exception:
            continue

    if not findings:
        return ModuleResult(error="github_org_deep: no org data for: " + handle)
    return ModuleResult(findings=findings)
