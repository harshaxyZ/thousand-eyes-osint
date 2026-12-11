"""GitLab extended profile OSINT — projects, groups, real name, activity.

GitLab has a fully public REST API for public profiles:
  - User profile: gitlab.com/api/v4/users?username={handle}
  - Projects: gitlab.com/api/v4/users/{id}/projects
  - Groups: gitlab.com/api/v4/users/{id}/groups (membership info)
  - Activity: gitlab.com/api/v4/users/{id}/events
  - SSH keys count: signals active developer
  - Contributed project emails (from commits — same as github_commits)

This is HIGH VALUE for:
  - European developers who prefer GitLab to GitHub
  - Enterprise/self-hosted GitLab instance users
  - DevOps engineers who use GitLab CI
"""
from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult

_GL = "https://gitlab.com/api/v4"


async def gitlab_extended(client: Client, seed: str) -> ModuleResult:
    """Deep GitLab profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gitlab_extended: no handle")

    findings: list[Finding] = []

    # 1. User search
    try:
        users = await client.get_json(
            _GL + "/users",
            params={"username": handle, "per_page": "1"},
            timeout=5.0,
        )
        if not isinstance(users, list) or not users:
            return ModuleResult(error="gitlab_extended: user not found on GitLab")

        user = users[0]
        user_id = user.get("id") or ""
        name = user.get("name") or ""
        username = user.get("username") or handle
        bio = user.get("bio") or user.get("bio_html") or ""
        location = user.get("location") or ""
        website = user.get("website_url") or ""
        org = user.get("organization") or ""
        job_title = user.get("job_title") or ""
        created_at = user.get("created_at") or ""
        avatar_url = user.get("avatar_url") or ""
        followers = user.get("followers") or 0
        following = user.get("following") or 0

        profile_url = "https://gitlab.com/" + username

        findings.append(Finding(
            kind="account", source="gitlab_extended",
            title="GitLab: " + name + " (@" + username + ")",
            url=profile_url,
            snippet=("id=" + str(user_id) + " org=" + org[:30] + " job=" + job_title[:30]),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "gitlab",
                  "constellation": ["gitlab"]},
        ))

        if name and name.lower() != handle.lower():
            findings.append(Finding(
                kind="identity", source="gitlab_extended",
                title="GitLab name: " + name,
                url=profile_url,
                snippet="GitLab full name=" + name,
                evidence="profile_page", tier=2,
                data={"class": "name", "value": name},
            ))

        if location:
            findings.append(Finding(
                kind="identity", source="gitlab_extended",
                title="GitLab location: " + location,
                url=profile_url,
                snippet="location=" + location,
                evidence="profile_page", tier=2,
                data={"class": "geo", "value": location},
            ))

        if org:
            findings.append(Finding(
                kind="identity", source="gitlab_extended",
                title="GitLab organization: " + org,
                url=profile_url,
                snippet="organization=" + org,
                evidence="profile_page", tier=2,
                data={"class": "employer", "value": org},
            ))

        if job_title:
            findings.append(Finding(
                kind="identity", source="gitlab_extended",
                title="GitLab job title: " + job_title,
                url=profile_url,
                snippet="job_title=" + job_title,
                evidence="profile_page", tier=2,
                data={"class": "occupation", "value": job_title},
            ))

        if website:
            findings.append(Finding(
                kind="signal", source="gitlab_extended",
                title="GitLab website: " + website[:60],
                url=website,
                snippet="Website from GitLab: " + website,
                evidence="profile_page", tier=2,
                data={"class": "webmention", "value": website},
            ))

        if bio:
            import re
            bio_clean = re.sub(r"<[^>]+>", " ", bio).strip()
            bio_clean = re.sub(r"\s+", " ", bio_clean)
            if len(bio_clean) > 5:
                findings.append(Finding(
                    kind="identity", source="gitlab_extended",
                    title="GitLab bio: " + bio_clean[:80],
                    url=profile_url,
                    snippet="bio=" + bio_clean[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": bio_clean[:300]},
                ))
                try:
                    from ..llm import analyse_bio
                    extracted = analyse_bio(bio_clean, "GitLab")
                    for field, value in extracted.items():
                        if value and isinstance(value, str) and len(value) > 2:
                            field_map = {"employer": "employer", "education": "education",
                                         "occupation": "occupation"}
                            if field in field_map:
                                findings.append(Finding(
                                    kind="identity", source="gitlab_extended",
                                    title="GitLab bio " + field + ": " + value[:60],
                                    url=profile_url,
                                    snippet="LLM: " + field + "=" + value,
                                    evidence="profile_page", tier=2,
                                    data={"class": field_map[field], "value": value},
                                ))
                except Exception:
                    pass

        # 2. Projects list
        if user_id:
            try:
                projects = await client.get_json(
                    _GL + "/users/" + str(user_id) + "/projects",
                    params={"per_page": "5", "order_by": "last_activity_at"},
                    timeout=5.0,
                )
                if isinstance(projects, list) and projects:
                    proj_names = [p.get("name") or "" for p in projects[:5]]
                    # Look for interesting names
                    findings.append(Finding(
                        kind="signal", source="gitlab_extended",
                        title="GitLab: " + str(len(projects)) + " public projects",
                        url=profile_url + "?tab=projects",
                        snippet="Projects: " + ", ".join(proj_names[:3]),
                        evidence="profile_page", tier=3,
                        data={"class": "metric", "value": str(len(projects)) + " GL projects",
                              "field": "tech_stack"},
                    ))

                    # Extract tech from project languages/tags
                    topics = []
                    for proj in projects[:5]:
                        topics.extend(proj.get("topics") or proj.get("tag_list") or [])
                    if topics:
                        for topic in set(topics[:5]):
                            findings.append(Finding(
                                kind="signal", source="gitlab_extended",
                                title="GitLab tech: " + topic,
                                url=profile_url,
                                snippet="Project topic/tag: " + topic,
                                evidence="profile_page", tier=3,
                                data={"class": "metric", "value": topic, "field": "tech_stack"},
                            ))
            except Exception:
                pass

    except Exception as exc:
        return ModuleResult(error="gitlab_extended: " + describe(exc))

    if not findings:
        return ModuleResult(error="gitlab_extended: no data found for @" + handle)
    return ModuleResult(findings=findings)
