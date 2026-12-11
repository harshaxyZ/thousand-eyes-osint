"""Bitbucket profile OSINT — repositories, real name, website, Atlassian identity.

Bitbucket has a fully open REST v2 API for public profiles.
Key identity signals:
  - display_name (often real name)
  - website (personal site pivot)
  - location
  - created_on (account age)
  - Public repository count + language breakdown
  - Team/workspace memberships (reveals employer sometimes)
  - Linked accounts (Atlassian ID → Jira/Confluence connections)
"""
from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult

_BB = "https://api.bitbucket.org/2.0"


async def bitbucket_profile(client: Client, seed: str) -> ModuleResult:
    """Fetch Bitbucket profile and public repository data."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="bitbucket_profile: no handle")

    findings: list[Finding] = []
    profile_url = "https://bitbucket.org/" + handle

    try:
        user = await client.get_json(
            _BB + "/users/" + handle,
            timeout=5.0,
        )
        if not isinstance(user, dict) or not user.get("account_id"):
            # Try workspace endpoint
            user = await client.get_json(
                _BB + "/workspaces/" + handle,
                timeout=5.0,
            ) or {}

        if not user:
            return ModuleResult(error="bitbucket_profile: not found on Bitbucket")

        display_name = user.get("display_name") or user.get("name") or ""
        nickname = user.get("nickname") or handle
        location = user.get("location") or ""
        website = user.get("website") or ""
        created_on = user.get("created_on") or ""
        account_id = user.get("account_id") or ""
        account_type = user.get("account_status") or user.get("type") or ""

        findings.append(Finding(
            kind="account", source="bitbucket_profile",
            title="Bitbucket: " + (display_name or nickname),
            url=profile_url,
            snippet="nick=" + nickname + " created=" + created_on[:10],
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bitbucket"},
        ))

        if display_name and display_name.lower() != handle.lower():
            findings.append(Finding(
                kind="identity", source="bitbucket_profile",
                title="Bitbucket display name: " + display_name,
                url=profile_url,
                snippet="Bitbucket display_name=" + display_name,
                evidence="profile_page", tier=2,
                data={"class": "name", "value": display_name},
            ))

        if location:
            findings.append(Finding(
                kind="identity", source="bitbucket_profile",
                title="Bitbucket location: " + location,
                url=profile_url,
                snippet="location=" + location,
                evidence="profile_page", tier=2,
                data={"class": "geo", "value": location},
            ))

        if website:
            findings.append(Finding(
                kind="signal", source="bitbucket_profile",
                title="Bitbucket website: " + website[:60],
                url=website,
                snippet="website=" + website,
                evidence="profile_page", tier=2,
                data={"class": "webmention", "value": website},
            ))

        if created_on:
            findings.append(Finding(
                kind="signal", source="bitbucket_profile",
                title="Bitbucket account since: " + created_on[:10],
                url=profile_url,
                snippet="Account created: " + created_on[:10],
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": "BB since " + created_on[:10],
                      "field": "history"},
            ))

        # Repositories
        try:
            repos_data = await client.get_json(
                _BB + "/repositories/" + handle,
                params={"pagelen": "10", "sort": "-updated_on"},
                timeout=5.0,
            )
            if isinstance(repos_data, dict):
                repos = repos_data.get("values") or []
                total = repos_data.get("size") or len(repos)
                if total > 0:
                    findings.append(Finding(
                        kind="signal", source="bitbucket_profile",
                        title="Bitbucket: " + str(total) + " public repos",
                        url=profile_url + "?tab=repositories",
                        snippet="Public repos: " + str(total),
                        evidence="profile_page", tier=3,
                        data={"class": "metric", "value": str(total) + " BB repos",
                              "field": "tech_stack"},
                    ))

                    # Language breakdown
                    langs = {}
                    for repo in repos:
                        lang = repo.get("language") or ""
                        if lang:
                            langs[lang] = langs.get(lang, 0) + 1
                    for lang, count in sorted(langs.items(), key=lambda x: -x[1])[:3]:
                        findings.append(Finding(
                            kind="signal", source="bitbucket_profile",
                            title="Bitbucket language: " + lang,
                            url=profile_url,
                            snippet="Bitbucket: uses " + lang + " (" + str(count) + " repos)",
                            evidence="profile_page", tier=3,
                            data={"class": "metric", "value": lang, "field": "tech_stack"},
                        ))
        except Exception:
            pass

    except Exception as exc:
        return ModuleResult(error="bitbucket_profile: " + describe(exc))

    if not findings:
        return ModuleResult(error="bitbucket_profile: no data for @" + handle)
    return ModuleResult(findings=findings)
