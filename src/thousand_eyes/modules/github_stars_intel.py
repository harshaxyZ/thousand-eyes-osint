"""GitHub stars and following intelligence — interest graph analysis.

GitHub's social graph reveals interests, tech stack, and community:

  1. Starred repositories:
     GET https://api.github.com/users/{handle}/starred?per_page=30
     Returns: repos with language, topic, description
     → Interest profiling: what do they care about?
     → Tech stack from starred repos
     → Community affiliation (AI, security, gaming, etc.)

  2. Following list:
     GET https://api.github.com/users/{handle}/following?per_page=10
     Returns: other GitHub users they follow
     → Professional community
     → Industry peers

  3. Followers:
     GET https://api.github.com/users/{handle}/followers?per_page=5
     → Who follows them → their reach/influence

  4. Repository topics mining:
     GET https://api.github.com/users/{handle}/repos?sort=pushed&per_page=10
     Extract topics from repos → keywords about their work

  5. GitHub Discussions participation:
     GET https://api.github.com/search/issues?q=author:{handle}+type:discussion
     Finds discussions they've started across GitHub

  6. GitHub Wiki edits:
     Some public wikis track editors
     GET https://github.com/{handle}/{repo}/wiki/_history

  7. GitHub Gist search:
     GET https://api.github.com/users/{handle}/gists?per_page=5
     Returns: gist descriptions, filenames, languages
     Gists often contain emails, scripts with personal data!

  8. GitHub Discussions author emails:
     Discussions and PR comments sometimes contain email signatures
"""
from __future__ import annotations

import re
from collections import Counter

from ..http import Client
from ..models import Finding, ModuleResult


async def github_stars_intel(client: Client, seed: str) -> ModuleResult:
    """GitHub interest graph: stars, following, gists, topics analysis."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_stars_intel: no handle")

    findings: list[Finding] = []

    # 1. Starred repos → interest graph
    try:
        starred = await client.get_json(
            "https://api.github.com/users/" + handle + "/starred",
            params={"per_page": "30"},
            timeout=4.0,
        )
        if isinstance(starred, list) and starred:
            # Count languages in starred repos
            languages = [r.get("language") or "" for r in starred if r.get("language")]
            topics = []
            for r in starred:
                topics.extend(r.get("topics") or [])

            lang_counts = Counter(languages)
            topic_counts = Counter(topics)

            top_langs = [l for l, _ in lang_counts.most_common(5)]
            top_topics = [t for t, _ in topic_counts.most_common(5)]

            if top_langs or top_topics:
                findings.append(Finding(
                    kind="signal", source="github_stars_intel",
                    title="GitHub interest graph: " + handle + " stars " + str(len(starred)) + " repos"
                          + (" | " + ", ".join(top_langs[:3]) if top_langs else ""),
                    url="https://github.com/" + handle + "?tab=stars",
                    snippet="Starred languages: " + ", ".join(top_langs[:5])
                            + " | Topics: " + ", ".join(top_topics[:5]),
                    evidence="api_check", tier=2,
                    data={"class": "interests",
                          "value": "langs=" + ",".join(top_langs[:3])},
                ))

            # Key interest areas from topics
            tech_domains = {
                "machine-learning": "AI/ML",
                "deep-learning": "AI/ML",
                "pytorch": "AI/ML",
                "tensorflow": "AI/ML",
                "security": "Security",
                "penetration-testing": "Security",
                "ctf": "Security/CTF",
                "blockchain": "Web3/Crypto",
                "web3": "Web3/Crypto",
                "game-development": "Games",
                "kubernetes": "DevOps",
                "docker": "DevOps",
                "privacy": "Privacy",
                "cryptography": "Cryptography",
            }
            matched_domains = []
            for t in top_topics:
                if t.lower() in tech_domains:
                    domain = tech_domains[t.lower()]
                    if domain not in matched_domains:
                        matched_domains.append(domain)

            if matched_domains:
                findings.append(Finding(
                    kind="signal", source="github_stars_intel",
                    title="GitHub interest areas: " + ", ".join(matched_domains[:4]),
                    url="https://github.com/" + handle + "?tab=stars",
                    snippet="Interest domains from starred repos: " + ", ".join(matched_domains),
                    evidence="api_check", tier=2,
                    data={"class": "interests",
                          "value": "domains=" + ",".join(matched_domains[:3])},
                ))
    except Exception:
        pass

    # 2. GitHub Gists (often contain emails and personal scripts)
    try:
        gists = await client.get_json(
            "https://api.github.com/users/" + handle + "/gists",
            params={"per_page": "10"},
            timeout=4.0,
        )
        if isinstance(gists, list) and gists:
            gist_count = len(gists)
            gist_files = []
            for g in gists[:5]:
                files = g.get("files") or {}
                gist_files.extend(files.keys())

            findings.append(Finding(
                kind="signal", source="github_stars_intel",
                title="GitHub Gists: " + str(gist_count) + " public gists",
                url="https://gist.github.com/" + handle,
                snippet="Gists: " + ", ".join(list(gist_files)[:5]),
                evidence="api_check", tier=2,
                data={"class": "account", "platform": "github_gist"},
            ))

            # Look for config files that might have emails
            config_gists = [g for g in gists if any(
                f.endswith((".gitconfig", ".ssh/config", ".env", "config.json", "settings.json"))
                for f in (g.get("files") or {}).keys()
            )]

            for gist in config_gists[:2]:
                raw_url = ""
                for fname, fdata in (gist.get("files") or {}).items():
                    if isinstance(fdata, dict):
                        raw_url = fdata.get("raw_url") or ""
                        break

                if raw_url:
                    try:
                        gist_text = (await client.get(raw_url, timeout=3.0)).text
                        emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', gist_text)
                        for em in emails[:1]:
                            em_lower = em.lower()
                            if not em_lower.endswith(("@example.com", "@github.com")):
                                findings.append(Finding(
                                    kind="identity", source="github_stars_intel",
                                    title="Email in GitHub Gist: " + em_lower,
                                    url=gist.get("html_url") or "https://gist.github.com/" + handle,
                                    snippet="Gist " + list(gist.get("files", {}).keys())[0] + ": " + em_lower,
                                    evidence="profile_page", tier=1,
                                    data={"class": "email", "value": em_lower},
                                    emit_lead={"kind": "email", "value": em_lower},
                                ))
                    except Exception:
                        pass
    except Exception:
        pass

    # 3. Following list (professional network)
    try:
        following = await client.get_json(
            "https://api.github.com/users/" + handle + "/following",
            params={"per_page": "10"},
            timeout=3.0,
        )
        if isinstance(following, list) and len(following) > 0:
            follow_logins = [f.get("login") or "" for f in following[:5] if f.get("login")]
            if follow_logins:
                findings.append(Finding(
                    kind="signal", source="github_stars_intel",
                    title="GitHub follows: " + ", ".join(follow_logins[:4]) + " ...",
                    url="https://github.com/" + handle + "?tab=following",
                    snippet="Following: " + ", ".join(follow_logins),
                    evidence="api_check", tier=3,
                    data={"class": "network", "value": "follows=" + ",".join(follow_logins[:3])},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="github_stars_intel: no star/gist data for: " + handle)
    return ModuleResult(findings=findings)
