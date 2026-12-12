"""Education platform arm — Coursera, edX, Udemy, Khan Academy, Duolingo, Codecademy,
Codewars, Exercism, Brilliant, Pluralsight.

Learning platforms often expose real names and course certificates publicly.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.I)
    return m.group(1).strip() if m else ""


async def coursera_profile(client: Client, seed: str) -> ModuleResult:
    """Coursera: online learning platform — og:title exposes learner name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="coursera_profile: no handle")

    url = f"https://www.coursera.org/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Coursera", " - Coursera"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("coursera", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="coursera_profile",
            title=f"Coursera: {handle}",
            url=url,
            snippet=f"Coursera learner profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "coursera_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def edx_profile(client: Client, seed: str) -> ModuleResult:
    """edX: online courses — public learner profile page."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="edx_profile: no handle")

    url = f"https://courses.edx.org/u/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | edX", " - edX"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("edx", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="edx_profile",
            title=f"edX: {handle}",
            url=url,
            snippet=f"edX learner profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "edx_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def udemy_profile(client: Client, seed: str) -> ModuleResult:
    """Udemy: online courses — og:title exposes instructor/learner name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="udemy_profile: no handle")

    url = f"https://www.udemy.com/user/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Udemy", " - Udemy"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("udemy", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="udemy_profile",
            title=f"Udemy: {handle}",
            url=url,
            snippet=f"Udemy instructor/learner profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "udemy_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def khan_academy(client: Client, seed: str) -> ModuleResult:
    """Khan Academy: free learning — public profile page."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="khan_academy: no handle")

    url = f"https://www.khanacademy.org/profile/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Khan Academy", " - Khan Academy"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("khan academy", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="khan_academy",
            title=f"Khan Academy: {handle}",
            url=url,
            snippet=f"Khan Academy profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "khan_academy",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def duolingo_profile(client: Client, seed: str) -> ModuleResult:
    """Duolingo: language learning — JSON API returns username, display name, XP."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="duolingo_profile: no handle")

    api_url = f"https://www.duolingo.com/2017-06-30/users?username={handle}"
    try:
        r = await client.get(api_url, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        data = r.json() if hasattr(r, "json") else {}
        users = (data or {}).get("users") or []
        if not users:
            return ModuleResult()
        user = users[0]
        username = user.get("username") or handle
        name = user.get("name") or username
        profile_url = f"https://www.duolingo.com/profile/{username}"
        return ModuleResult(findings=[Finding(
            kind="account", source="duolingo_profile",
            title=f"Duolingo: {username}",
            url=profile_url,
            snippet=f"Duolingo language learner: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "duolingo_profile",
                  "value": username, "url": profile_url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


async def codecademy_profile(client: Client, seed: str) -> ModuleResult:
    """Codecademy: coding education — og:title exposes learner name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="codecademy_profile: no handle")

    url = f"https://www.codecademy.com/profiles/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Codecademy", " - Codecademy"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("codecademy", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="codecademy_profile",
            title=f"Codecademy: {handle}",
            url=url,
            snippet=f"Codecademy learner profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "codecademy_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def codewars_profile(client: Client, seed: str) -> ModuleResult:
    """Codewars: coding challenges — JSON API returns username, real name, honor."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="codewars_profile: no handle")

    api_url = f"https://www.codewars.com/api/v1/users/{handle}"
    try:
        r = await client.get(api_url, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        data = r.json() if hasattr(r, "json") else {}
        username = (data or {}).get("username") or handle
        name = (data or {}).get("name") or username
        honor = (data or {}).get("honor") or 0
        profile_url = f"https://www.codewars.com/users/{username}"
        return ModuleResult(findings=[Finding(
            kind="account", source="codewars_profile",
            title=f"Codewars: {username}",
            url=profile_url,
            snippet=f"Codewars coder: {name} (honor: {honor})",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "codewars_profile",
                  "value": username, "url": profile_url, "display_name": name,
                  "honor": honor},
        )])
    except Exception:
        return ModuleResult()


async def exercism_profile(client: Client, seed: str) -> ModuleResult:
    """Exercism: coding exercises — og:title exposes learner name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="exercism_profile: no handle")

    url = f"https://exercism.org/profiles/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Exercism", " - Exercism", "'s profile | Exercism"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("exercism", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="exercism_profile",
            title=f"Exercism: {handle}",
            url=url,
            snippet=f"Exercism programming practice profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "exercism_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def brilliant_org(client: Client, seed: str) -> ModuleResult:
    """Brilliant.org: math and science learning — og:title exposes learner name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="brilliant_org: no handle")

    url = f"https://brilliant.org/profile/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Brilliant", " - Brilliant"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("brilliant", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="brilliant_org",
            title=f"Brilliant.org: {handle}",
            url=url,
            snippet=f"Brilliant.org STEM learning profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "brilliant_org",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def pluralsight_profile(client: Client, seed: str) -> ModuleResult:
    """Pluralsight: tech skills platform — og:title exposes learner/author name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="pluralsight_profile: no handle")

    url = f"https://app.pluralsight.com/profile/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Pluralsight", " - Pluralsight"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("pluralsight", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="pluralsight_profile",
            title=f"Pluralsight: {handle}",
            url=url,
            snippet=f"Pluralsight tech skills profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pluralsight_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
