"""Deep enrichment for confirmed accounts.

Extracts MAXIMUM public information from confirmed social profiles:
- LinkedIn: name, employer, role, education, connections count
- Instagram: followers, following, bio, post count, location
- Twitter/X: bio, followers, joined date, pinned tweet
- Reddit: karma, top subreddits, account age, post/comment count
- Spotify: public playlists, followers (if profile is public)
- GitHub: (handled by github arm)

This runs ONLY when a handle is confirmed (email-keyed or 2+ sources).
"""

from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


async def linkedin_public(client: Client, seed: str) -> ModuleResult:
    """Scrape public LinkedIn profile for confirmed handle."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="linkedin: no handle")

    # LinkedIn public profiles use /in/{handle}
    url = "https://www.linkedin.com/in/" + handle
    try:
        resp = await client.get(url, headers={"User-Agent": _UA}, timeout=12.0)
    except Exception as exc:
        return ModuleResult(error="linkedin: " + describe(exc))

    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="linkedin: status " + str(resp.status_code))

    body = resp.text
    findings = []

    # Extract name from og:title or title tag
    og_title = re.search(r'<meta property="og:title" content="([^"]+)"', body)
    if og_title and "|" in og_title.group(1):
        name = og_title.group(1).split("|")[0].strip()
        if name and len(name) > 2 and "linkedin" not in name.lower():
            findings.append(Finding(
                kind="identity", source="linkedin_public",
                title="LinkedIn name: " + name, url=url,
                snippet='og:title="' + name + '"',
                evidence="profile_page", tier=1,
                data={"class": "name", "value": name}
            ))

    # Extract headline/role
    headline = re.search(r'"headline":"([^"]+)"', body)
    if headline:
        role = headline.group(1)[:120]
        findings.append(Finding(
            kind="signal", source="linkedin_public",
            title="LinkedIn headline: " + role, url=url,
            snippet="headline=" + role,
            tier=2, data={"class": "record", "value": role}
        ))

    # Connections/followers
    conn_match = re.search(r'"connectionsCount":(\d+)', body)
    if conn_match:
        findings.append(Finding(
            kind="signal", source="linkedin_public",
            title="LinkedIn connections: " + conn_match.group(1),
            url=url, snippet="connectionsCount=" + conn_match.group(1),
            tier=3, data={"class": "metric"}
        ))

    # Location
    loc_match = re.search(r'"geoLocationName":"([^"]+)"', body)
    if loc_match:
        findings.append(Finding(
            kind="signal", source="linkedin_public",
            title="LinkedIn location: " + loc_match.group(1),
            url=url, snippet='geoLocationName="' + loc_match.group(1) + '"',
            tier=2, data={"class": "geo", "value": loc_match.group(1)}
        ))

    # Company/employer from experience section
    company_matches = re.findall(r'"companyName":"([^"]+)"', body)
    for company in company_matches[:2]:  # first 2 employers
        if company and len(company) > 1 and company.lower() not in ("linkedin",):
            findings.append(Finding(
                kind="signal", source="linkedin_public",
                title="LinkedIn employer: " + company,
                url=url, snippet='companyName="' + company + '"',
                tier=2, data={"class": "record", "value": company, "field": "employer"}
            ))
            break  # just the most recent

    # Education/school
    school_matches = re.findall(r'"schoolName":"([^"]+)"', body)
    for school in school_matches[:2]:
        if school and len(school) > 1:
            findings.append(Finding(
                kind="signal", source="linkedin_public",
                title="LinkedIn education: " + school,
                url=url, snippet='schoolName="' + school + '"',
                tier=2, data={"class": "record", "value": school, "field": "education"}
            ))
            break

    # Skills from JSON-LD
    skills_m = re.findall(r'"name":"([A-Za-z][A-Za-z0-9+ ]{3,30})"', body)
    # filter to things that look like tech skills
    _TECH = {"python", "javascript", "java", "react", "node", "aws", "sql", "git",
             "docker", "kubernetes", "typescript", "go", "rust", "c++", "linux",
             "machine learning", "data science", "cloud", "devops", "android", "ios"}
    tech_skills = [s for s in skills_m if s.lower() in _TECH][:5]
    if tech_skills:
        findings.append(Finding(
            kind="signal", source="linkedin_public",
            title="LinkedIn skills: " + ", ".join(tech_skills),
            url=url, snippet="skills from LinkedIn JSON-LD",
            tier=3, data={"class": "metric", "value": "Skills: " + ", ".join(tech_skills),
                          "field": "tech_stack"}
        ))

    return ModuleResult(findings=findings)


async def reddit_deep(client: Client, seed: str) -> ModuleResult:
    """Deep Reddit profile: karma, age, top subreddits."""
    handle = seed.strip().lstrip("u/")
    if not handle or len(handle) < 3:
        return ModuleResult(skipped="reddit_deep: no handle")

    url = "https://www.reddit.com/user/" + handle + "/about.json"
    try:
        data = await client.get_json(url, headers={
            "User-Agent": "thousand-eyes/1.0 osint-self-audit"
        }, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="reddit_deep: " + describe(exc))

    if not data or "error" in data:
        return ModuleResult()

    info = data.get("data", {})
    findings = []

    name = info.get("name", "")
    if name:
        findings.append(Finding(
            kind="account", source="reddit_deep",
            title="Reddit: " + name, url="https://www.reddit.com/user/" + name,
            snippet="reddit account confirmed", evidence="profile_page",
            tier=2, data={"platform": "reddit", "class": "account",
                          "verified_title": name, "tied_back": True}
        ))

    karma = info.get("link_karma", 0) + info.get("comment_karma", 0)
    if karma:
        findings.append(Finding(
            kind="signal", source="reddit_deep",
            title="Reddit karma: " + str(karma),
            url="https://www.reddit.com/user/" + handle,
            snippet="link_karma=" + str(info.get("link_karma", 0)) +
                    " comment_karma=" + str(info.get("comment_karma", 0)),
            tier=3, data={"class": "metric"}
        ))

    # Account age from created_utc
    created = info.get("created_utc")
    if created:
        import datetime
        dt = datetime.datetime.fromtimestamp(float(created), tz=datetime.timezone.utc)
        findings.append(Finding(
            kind="exposure", source="reddit_deep",
            title="reddit account created " + dt.strftime("%Y-%m-%d"),
            url="https://www.reddit.com/user/" + handle,
            snippet="created_utc=" + str(int(created)),
            tier=2, data={"class": "webmention",
                          "value": "reddit account created " + dt.strftime("%Y-%m-%d")}
        ))

    # Is mod
    if info.get("is_mod"):
        findings.append(Finding(
            kind="signal", source="reddit_deep",
            title="Reddit moderator (public subreddits)",
            url="https://www.reddit.com/user/" + handle,
            snippet="is_mod=true", tier=3, data={"class": "metric"}
        ))

    return ModuleResult(findings=findings)


async def spotify_public(client: Client, seed: str) -> ModuleResult:
    """Scrape public Spotify profile for user data."""
    # Spotify user profiles: open.spotify.com/user/{handle}
    handle = seed.strip()
    if not handle:
        return ModuleResult(skipped="spotify: no handle")

    url = "https://open.spotify.com/user/" + handle
    try:
        resp = await client.get(url, headers={"User-Agent": _UA}, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="spotify: " + describe(exc))

    if resp.status_code == 404:
        return ModuleResult()
    if resp.status_code != 200:
        return ModuleResult(error="spotify: status " + str(resp.status_code))

    body = resp.text
    findings = []

    # Extract display name
    name_m = re.search(r'"name":"([^"]+)","type":"user"', body)
    if name_m:
        name = name_m.group(1)
        findings.append(Finding(
            kind="identity", source="spotify_public",
            title="Spotify display name: " + name, url=url,
            snippet='"name":"' + name + '","type":"user"',
            evidence="profile_page", tier=1,
            data={"class": "name", "value": name}
        ))

    # Follower count
    followers_m = re.search(r'"followers":\{"href":null,"total":(\d+)\}', body)
    if followers_m:
        findings.append(Finding(
            kind="signal", source="spotify_public",
            title="Spotify followers: " + followers_m.group(1),
            url=url, snippet="followers.total=" + followers_m.group(1),
            tier=3, data={"class": "metric"}
        ))

    # Public playlists count
    playlists_m = re.search(r'"public_playlists_count":(\d+)', body)
    if playlists_m:
        findings.append(Finding(
            kind="signal", source="spotify_public",
            title="Spotify public playlists: " + playlists_m.group(1),
            url=url, snippet="public_playlists_count=" + playlists_m.group(1),
            tier=3, data={"class": "metric"}
        ))

    # Country
    country_m = re.search(r'"country":"([A-Z]{2})"', body)
    if country_m:
        findings.append(Finding(
            kind="signal", source="spotify_public",
            title="Spotify account country: " + country_m.group(1),
            url=url, snippet='country="' + country_m.group(1) + '"',
            tier=2, data={"class": "geo", "value": country_m.group(1)}
        ))

    return ModuleResult(findings=findings)


async def github_orgs(client: Client, seed: str) -> ModuleResult:
    """GitHub organisation memberships — gold for identifying employer/team.

    Hacker use: confirms employer, finds colleagues on the same org, spots
    private repos the person contributes to through commit email leakage.
    """
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_orgs: no handle")

    url = "https://api.github.com/users/" + handle + "/orgs"
    try:
        data = await client.get_json(url, headers={
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "thousand-eyes/1.0 osint-self-audit",
        }, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="github_orgs: " + describe(exc))

    if not isinstance(data, list):
        return ModuleResult()

    findings = []
    for org in data[:20]:  # max 20 orgs shown publicly
        org_name = org.get("login", "")
        if not org_name:
            continue
        org_url = "https://github.com/" + org_name
        description = org.get("description") or ""
        findings.append(Finding(
            kind="signal", source="github_orgs",
            title="GitHub org membership: " + org_name,
            url=org_url,
            snippet="github orgs: " + org_name + (" — " + description[:80] if description else ""),
            evidence="profile_page", tier=2,
            data={"class": "record", "value": org_name, "org_url": org_url}
        ))

    return ModuleResult(findings=findings)


async def github_repos_stats(client: Client, seed: str) -> ModuleResult:
    """GitHub public repos: languages, stars, topics — reveals tech stack.

    Hacker use: maps the target's skills, employer (via org repos), and
    sometimes leaks work email via commit signatures.
    """
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="github_repos_stats: no handle")

    url = ("https://api.github.com/users/" + handle +
           "/repos?sort=pushed&per_page=30&type=owner")
    try:
        repos = await client.get_json(url, headers={
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "thousand-eyes/1.0 osint-self-audit",
        }, timeout=10.0)
    except Exception as exc:
        return ModuleResult(error="github_repos_stats: " + describe(exc))

    if not isinstance(repos, list) or not repos:
        return ModuleResult()

    from collections import Counter
    lang_counter: Counter = Counter()
    total_stars = 0
    all_topics: list[str] = []

    for r in repos:
        lang = r.get("language")
        if lang:
            lang_counter[lang] += 1
        total_stars += r.get("stargazers_count", 0)
        all_topics.extend(r.get("topics", []))

    findings = []
    base = "https://github.com/" + handle

    if lang_counter:
        top_langs = ", ".join(l for l, _ in lang_counter.most_common(5))
        findings.append(Finding(
            kind="signal", source="github_repos_stats",
            title="GitHub top languages: " + top_langs,
            url=base,
            snippet="language distribution: " + str(dict(lang_counter.most_common(5))),
            tier=2, data={"class": "metric", "value": top_langs}
        ))

    if total_stars:
        findings.append(Finding(
            kind="signal", source="github_repos_stats",
            title="GitHub total stars: " + str(total_stars),
            url=base,
            snippet="total_stars=" + str(total_stars),
            tier=3, data={"class": "metric"}
        ))

    if all_topics:
        top_topics = ", ".join(Counter(all_topics).most_common(5)[i][0]
                               for i in range(min(5, len(all_topics))))
        findings.append(Finding(
            kind="signal", source="github_repos_stats",
            title="GitHub repo topics: " + top_topics,
            url=base,
            snippet="topics: " + top_topics,
            tier=3, data={"class": "metric", "value": top_topics}
        ))

    return ModuleResult(findings=findings)
