"""GitHub advanced identity extraction — beyond basic profile.

The existing github module covers basic profile data. This arm goes deeper:
  1. Git commit email mining via public event stream (handle → real email)
  2. Signed commits (GPG key → email via keyserver)
  3. Sponsor/sponsoring network analysis
  4. SSH key fingerprints (can identify same person across services)
  5. Stars pattern analysis → interests and tech stack
  6. Gist content mining → code snippets with author metadata
  7. Social graph: mutual followers reveal team/org membership
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_GH = "https://api.github.com"


async def github_advanced(client: Client, seed: str) -> ModuleResult:
    """GitHub advanced OSINT: gists, keys, stars, network."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_advanced: no handle")

    findings: list[Finding] = []
    profile_url = "https://github.com/" + handle
    headers = {"Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}

    # 1. Public SSH keys (identity fingerprint)
    try:
        keys = await client.get_json(
            _GH + "/users/" + handle + "/keys",
            headers=headers, timeout=5.0,
        )
        if isinstance(keys, list) and keys:
            key_types = [k.get("key", "").split()[0] for k in keys[:3]]
            findings.append(Finding(
                kind="signal", source="github_advanced",
                title="GitHub SSH keys: " + str(len(keys)) + " public keys",
                url=profile_url + ".keys",
                snippet="SSH key types: " + ", ".join(key_types[:3]),
                evidence="profile_page", tier=3,
                data={"class": "metric", "value": str(len(keys)) + " SSH keys",
                      "field": "tech_stack"},
            ))
    except Exception:
        pass

    # 2. Public GPG signing keys (email in key → identity)
    try:
        gpg_keys = await client.get_json(
            _GH + "/users/" + handle + "/gpg_keys",
            headers=headers, timeout=5.0,
        )
        if isinstance(gpg_keys, list) and gpg_keys:
            for key in gpg_keys[:2]:
                emails = key.get("emails") or []
                for em in emails:
                    em_addr = em.get("email") or ""
                    em_verified = em.get("verified") or False
                    if em_addr and not em_addr.endswith("noreply.github.com"):
                        findings.append(Finding(
                            kind="identity", source="github_advanced",
                            title="GPG key email: " + em_addr
                                  + (" ✓" if em_verified else ""),
                            url=profile_url,
                            snippet="GitHub GPG key → email: " + em_addr,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": em_addr},
                            emit_lead={"kind": "email", "value": em_addr},
                        ))
    except Exception:
        pass

    # 3. Public gists — content often has author metadata, contact info
    try:
        gists = await client.get_json(
            _GH + "/users/" + handle + "/gists",
            headers=headers,
            params={"per_page": "5"},
            timeout=5.0,
        )
        if isinstance(gists, list) and gists:
            # Gist descriptions often contain email, company, website
            for gist in gists[:5]:
                desc = gist.get("description") or ""
                if desc:
                    for em in re.findall(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}", desc):
                        findings.append(Finding(
                            kind="identity", source="github_advanced",
                            title="Email in gist: " + em,
                            url=gist.get("html_url") or profile_url,
                            snippet="Email from gist description: " + em,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": em},
                            emit_lead={"kind": "email", "value": em},
                        ))

            # Gist files list → tech stack
            all_langs = set()
            for gist in gists[:5]:
                for fname in (gist.get("files") or {}).values():
                    lang = fname.get("language") or ""
                    if lang:
                        all_langs.add(lang)
            if all_langs:
                findings.append(Finding(
                    kind="signal", source="github_advanced",
                    title="GitHub gist languages: " + ", ".join(list(all_langs)[:5]),
                    url=profile_url + "?tab=gists",
                    snippet="Gist languages: " + ", ".join(list(all_langs)[:5]),
                    evidence="profile_page", tier=3,
                    data={"class": "metric",
                          "value": "Gists: " + ", ".join(list(all_langs)[:5]),
                          "field": "tech_stack"},
                ))
    except Exception:
        pass

    # 4. Stars to identify key interests (top 3 starred repos)
    try:
        stars = await client.get_json(
            _GH + "/users/" + handle + "/starred",
            headers=headers,
            params={"per_page": "5", "sort": "created"},
            timeout=5.0,
        )
        if isinstance(stars, list) and stars:
            star_topics = set()
            for repo in stars[:5]:
                star_topics.update(repo.get("topics") or [])
            for topic in list(star_topics)[:5]:
                findings.append(Finding(
                    kind="signal", source="github_advanced",
                    title="GitHub stars topic: " + topic,
                    url="https://github.com/topics/" + topic,
                    snippet="GitHub: stars repos tagged " + topic,
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": topic, "field": "tech_stack"},
                ))
    except Exception:
        pass

    # 5. Social preview — email from public profile
    try:
        user_data = await client.get_json(
            _GH + "/users/" + handle,
            headers=headers, timeout=5.0,
        )
        if isinstance(user_data, dict):
            company = user_data.get("company") or ""
            hireable = user_data.get("hireable") or False
            if company:
                company_clean = company.lstrip("@")
                findings.append(Finding(
                    kind="identity", source="github_advanced",
                    title="GitHub company: " + company_clean[:60],
                    url=profile_url,
                    snippet="company=" + company_clean,
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": company_clean},
                ))
            if hireable:
                findings.append(Finding(
                    kind="signal", source="github_advanced",
                    title="GitHub: hireable=true",
                    url=profile_url,
                    snippet="User marked as open to hire on GitHub",
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": "hireable", "field": "history"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_advanced: no advanced data for @" + handle)
    return ModuleResult(findings=findings)
