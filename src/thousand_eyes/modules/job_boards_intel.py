"""Job board platform arms — Indeed, ZipRecruiter, CareerBuilder, Monster, Dice,
SimplyHired, Lemon.io, Braintrust, Gun.io, Remote OK, We Work Remotely, FlexJobs,
PowerToFly, Authentic Jobs, Jooble.

Job boards often have public candidate profiles with real names, skills,
work history, and location data.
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


def _clean(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        idx = title.lower().rfind(suf.lower())
        if idx != -1:
            title = title[:idx].strip().rstrip("-–|").strip()
    return title


async def indeed_profile(client: Client, seed: str) -> ModuleResult:
    """Indeed: public resume profile — og:title may expose real name and headline."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="indeed_profile: no handle")

    url = f"https://www.indeed.com/r/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Indeed", "- Indeed", "Indeed")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="indeed_profile",
            title=f"Indeed: {handle}",
            url=url,
            snippet=f"Indeed resume profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "indeed", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def ziprecruiter_profile(client: Client, seed: str) -> ModuleResult:
    """ZipRecruiter: candidate profile — check for public profile page."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="ziprecruiter_profile: no handle")

    url = f"https://www.ziprecruiter.com/candidate/profile/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| ZipRecruiter", "- ZipRecruiter", "ZipRecruiter")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ziprecruiter_profile",
            title=f"ZipRecruiter: {handle}",
            url=url,
            snippet=f"ZipRecruiter candidate profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ziprecruiter", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def careerbuilder_profile(client: Client, seed: str) -> ModuleResult:
    """CareerBuilder: job seeker profile — check for public resume page."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="careerbuilder_profile: no handle")

    url = f"https://www.careerbuilder.com/profile/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| CareerBuilder", "- CareerBuilder", "CareerBuilder")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="careerbuilder_profile",
            title=f"CareerBuilder: {handle}",
            url=url,
            snippet=f"CareerBuilder profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "careerbuilder", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def monster_profile(client: Client, seed: str) -> ModuleResult:
    """Monster.com: job seeker profile — og:title may reveal real name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="monster_profile: no handle")

    url = f"https://my.monster.com/profile/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Monster", "- Monster", "Monster.com")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="monster_profile",
            title=f"Monster.com: {handle}",
            url=url,
            snippet=f"Monster.com job seeker profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "monster", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def dice_profile(client: Client, seed: str) -> ModuleResult:
    """Dice.com: tech job board profile — check for public member page."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="dice_profile: no handle")

    url = f"https://www.dice.com/member/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Dice", "- Dice", "Dice.com")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dice_profile",
            title=f"Dice.com: {handle}",
            url=url,
            snippet=f"Dice.com tech job board member profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "dice", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def simplyhired_profile(client: Client, seed: str) -> ModuleResult:
    """SimplyHired: company/employer profile — check for public page."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="simplyhired_profile: no handle")

    url = f"https://www.simplyhired.com/company/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| SimplyHired", "- SimplyHired", "SimplyHired")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="simplyhired_profile",
            title=f"SimplyHired: {handle}",
            url=url,
            snippet=f"SimplyHired company/employer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "simplyhired", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def lemon_io_profile(client: Client, seed: str) -> ModuleResult:
    """Lemon.io: developer marketplace — og:title exposes developer name and skills."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="lemon_io_profile: no handle")

    url = f"https://lemon.io/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Lemon.io", "- Lemon.io", "Lemon.io")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="lemon_io_profile",
            title=f"Lemon.io: {handle}",
            url=url,
            snippet=f"Lemon.io developer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lemon_io", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def braintrust_profile(client: Client, seed: str) -> ModuleResult:
    """Braintrust: web3 talent network — check for public freelancer profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="braintrust_profile: no handle")

    url = f"https://app.usebraintrust.com/talent/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Braintrust", "- Braintrust", "Braintrust")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="braintrust_profile",
            title=f"Braintrust: {handle}",
            url=url,
            snippet=f"Braintrust talent network profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "braintrust", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def gun_io_profile(client: Client, seed: str) -> ModuleResult:
    """Gun.io: vetted developer marketplace — check for public freelancer profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gun_io_profile: no handle")

    url = f"https://gun.io/hire/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Gun.io", "- Gun.io", "Gun.io")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gun_io_profile",
            title=f"Gun.io: {handle}",
            url=url,
            snippet=f"Gun.io developer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gun_io", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def remoteok_profile(client: Client, seed: str) -> ModuleResult:
    """Remote OK: remote job board — check for public user profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="remoteok_profile: no handle")

    url = f"https://remoteok.com/@{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Remote OK", "- Remote OK", "Remote OK")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="remoteok_profile",
            title=f"Remote OK: {handle}",
            url=url,
            snippet=f"Remote OK user profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "remoteok", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def weworkremotely_profile(client: Client, seed: str) -> ModuleResult:
    """We Work Remotely: remote job board — check for public author/company profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="weworkremotely_profile: no handle")

    url = f"https://weworkremotely.com/author/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| We Work Remotely", "- We Work Remotely", "We Work Remotely")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="weworkremotely_profile",
            title=f"We Work Remotely: {handle}",
            url=url,
            snippet=f"We Work Remotely author/company profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "weworkremotely", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def flexjobs_profile(client: Client, seed: str) -> ModuleResult:
    """FlexJobs: flexible & remote job board — check for public profile page."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="flexjobs_profile: no handle")

    url = f"https://www.flexjobs.com/profile/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| FlexJobs", "- FlexJobs", "FlexJobs")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="flexjobs_profile",
            title=f"FlexJobs: {handle}",
            url=url,
            snippet=f"FlexJobs flexible job board profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "flexjobs", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def powertofly_profile(client: Client, seed: str) -> ModuleResult:
    """PowerToFly: diversity-focused job platform — check for public profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="powertofly_profile: no handle")

    url = f"https://powertofly.com/profile/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| PowerToFly", "- PowerToFly", "PowerToFly")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="powertofly_profile",
            title=f"PowerToFly: {handle}",
            url=url,
            snippet=f"PowerToFly diversity job platform profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "powertofly", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def authentic_jobs_profile(client: Client, seed: str) -> ModuleResult:
    """Authentic Jobs: design/dev job board — check for public employer/author profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="authentic_jobs_profile: no handle")

    url = f"https://authenticjobs.com/author/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Authentic Jobs", "- Authentic Jobs", "Authentic Jobs")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="authentic_jobs_profile",
            title=f"Authentic Jobs: {handle}",
            url=url,
            snippet=f"Authentic Jobs design/dev job board profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "authentic_jobs", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def jooble_profile(client: Client, seed: str) -> ModuleResult:
    """Jooble: global job search aggregator — check for public company profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="jooble_profile: no handle")

    url = f"https://jooble.org/employer/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Jooble", "- Jooble", "Jooble")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="jooble_profile",
            title=f"Jooble: {handle}",
            url=url,
            snippet=f"Jooble employer/company profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "jooble", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()
