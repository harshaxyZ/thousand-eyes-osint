"""GitHub organization OSINT — company/org identity and member exposure.

When we find a GitHub username that is an ORGANIZATION (not a user):
  - Organization profile: company name, blog/website, location, email
  - Public member list: all public members (reveals team)
  - Repository list: tech stack, project names
  - Sponsoring/sponsored: open source financial relationships
  - GitHub Actions: workflow files can expose internal URLs, secrets names

This arm complements github_advanced.py which covers personal accounts.
It's especially useful when a domain like 'example.com' leads to a
GitHub org 'github.com/exampleco' via corporate_intel.

Also covers GitHub user orgs: list all orgs a user belongs to — each
org is a potential employer pivot.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_GH = "https://api.github.com"


async def github_org_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub organization OSINT and user→org membership."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_org_intel: no handle")

    findings: list[Finding] = []
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}

    # 1. Try as org first
    try:
        org_data = await client.get_json(
            _GH + "/orgs/" + handle,
            headers=headers, timeout=5.0,
        )
        if isinstance(org_data, dict) and org_data.get("type") == "Organization":
            org_name = org_data.get("name") or ""
            org_desc = org_data.get("description") or ""
            org_location = org_data.get("location") or ""
            org_email = org_data.get("email") or ""
            org_blog = org_data.get("blog") or ""
            org_company = org_data.get("company") or ""
            public_repos = org_data.get("public_repos") or 0
            public_members = org_data.get("public_members_url") or ""
            org_verified = org_data.get("is_verified") or False
            org_created = org_data.get("created_at") or ""

            findings.append(Finding(
                kind="account", source="github_org_intel",
                title="GitHub Org: " + (org_name or handle)
                      + (" ✓" if org_verified else ""),
                url="https://github.com/" + handle,
                snippet="name=" + org_name + " repos=" + str(public_repos),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "github_org"},
            ))

            if org_name:
                findings.append(Finding(
                    kind="identity", source="github_org_intel",
                    title="GitHub Org name: " + org_name,
                    url="https://github.com/" + handle,
                    snippet="org name=" + org_name,
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": org_name},
                ))

            if org_location:
                findings.append(Finding(
                    kind="identity", source="github_org_intel",
                    title="GitHub Org location: " + org_location,
                    url="https://github.com/" + handle,
                    snippet="org location=" + org_location,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": org_location},
                ))

            if org_email:
                findings.append(Finding(
                    kind="identity", source="github_org_intel",
                    title="GitHub Org email: " + org_email,
                    url="https://github.com/" + handle,
                    snippet="org email=" + org_email,
                    evidence="profile_page", tier=1,
                    data={"class": "email", "value": org_email},
                    emit_lead={"kind": "email", "value": org_email},
                ))

            if org_blog:
                findings.append(Finding(
                    kind="signal", source="github_org_intel",
                    title="GitHub Org website: " + org_blog[:60],
                    url=org_blog if org_blog.startswith("http") else "https://" + org_blog,
                    snippet="org blog=" + org_blog,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": org_blog},
                ))

            # Public members
            try:
                members = await client.get_json(
                    _GH + "/orgs/" + handle + "/public_members",
                    headers=headers,
                    params={"per_page": "5"},
                    timeout=5.0,
                )
                if isinstance(members, list) and members:
                    member_logins = [m.get("login") or "" for m in members[:5]]
                    findings.append(Finding(
                        kind="signal", source="github_org_intel",
                        title="GitHub Org public members: " + ", ".join(m for m in member_logins[:3] if m),
                        url="https://github.com/orgs/" + handle + "/people",
                        snippet="Public members: " + ", ".join(m for m in member_logins[:5] if m),
                        evidence="profile_page", tier=2,
                        data={"class": "metric",
                              "value": str(len(members)) + " public members",
                              "field": "employer"},
                    ))
            except Exception:
                pass

            return ModuleResult(findings=findings)

    except Exception:
        pass

    # 2. Try as user and list their orgs
    try:
        user_orgs = await client.get_json(
            _GH + "/users/" + handle + "/orgs",
            headers=headers,
            params={"per_page": "5"},
            timeout=5.0,
        )
        if isinstance(user_orgs, list) and user_orgs:
            for org in user_orgs[:5]:
                org_login = org.get("login") or ""
                org_desc = org.get("description") or ""
                if org_login:
                    findings.append(Finding(
                        kind="signal", source="github_org_intel",
                        title="GitHub member of: " + org_login,
                        url="https://github.com/" + org_login,
                        snippet="GitHub org membership: " + org_login
                                + (" — " + org_desc[:50] if org_desc else ""),
                        evidence="profile_page", tier=2,
                        data={"class": "employer", "value": org_login},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_org_intel: no org data for @" + handle)
    return ModuleResult(findings=findings)
