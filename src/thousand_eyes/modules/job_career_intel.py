"""Job/career and freelance marketplace intelligence.

Professional identity, resume, and freelance platform profiles.

Sources:
  LinkedIn og:title, Glassdoor, Indeed, Monster, ZipRecruiter, Wellfound,
  Hired, Toptal, Upwork, Fiverr, Freelancer, Guru, PeoplePerHour,
  WorkMarket, 99designs — all public HTML og:title detection.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def linkedin_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """LinkedIn public profile og:title (name + headline)."""
        h = _h(seed)
        r = await client.get(f"https://www.linkedin.com/in/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | LinkedIn", "| LinkedIn", " - LinkedIn")
        if not title:
            return ModuleResult()
        url = f"https://www.linkedin.com/in/{h}"
        snippet = f"LinkedIn: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="linkedin_deep_intel",
            title=f"LinkedIn: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "linkedin", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def glassdoor_intel_new(client: Client, seed: str) -> ModuleResult:
    try:
        """Glassdoor member profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.glassdoor.com/member/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Glassdoor", "| Glassdoor")
        if not title:
            return ModuleResult()
        url = f"https://www.glassdoor.com/member/{h}"
        snippet = f"Glassdoor: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="glassdoor_intel_new",
            title=f"Glassdoor: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "glassdoor", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def indeed_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Indeed resume profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.indeed.com/r/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Indeed", "| Indeed", " - Indeed.com")
        if not title:
            return ModuleResult()
        url = f"https://www.indeed.com/r/{h}"
        snippet = f"Indeed resume: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="indeed_intel",
            title=f"Indeed: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "indeed", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def monster_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Monster resume profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.monster.com/profile/detail/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Monster", "| Monster", " - Monster.com")
        if not title:
            return ModuleResult()
        url = f"https://www.monster.com/profile/detail/{h}"
        snippet = f"Monster: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="monster_intel",
            title=f"Monster: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "monster", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def ziprecruiter_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ZipRecruiter candidate profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.ziprecruiter.com/candidate/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | ZipRecruiter", "| ZipRecruiter")
        if not title:
            return ModuleResult()
        url = f"https://www.ziprecruiter.com/candidate/{h}"
        snippet = f"ZipRecruiter: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="ziprecruiter_intel",
            title=f"ZipRecruiter: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ziprecruiter", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def wellfound_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Wellfound (AngelList talent) profile og:title."""
        h = _h(seed)
        r = await client.get(f"https://wellfound.com/u/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Wellfound", "| Wellfound")
        if not title:
            return ModuleResult()
        url = f"https://wellfound.com/u/{h}"
        snippet = f"Wellfound: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="wellfound_intel",
            title=f"Wellfound: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wellfound", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def hired_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Hired.com candidate profile detection."""
        h = _h(seed)
        r = await client.get(f"https://hired.com/candidates/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Hired", "| Hired", " - Hired")
        if not title:
            return ModuleResult()
        url = f"https://hired.com/candidates/{h}"
        snippet = f"Hired: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="hired_intel",
            title=f"Hired: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hired", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def toptal_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Toptal freelancer profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.toptal.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Toptal", "| Toptal", " - Toptal")
        if not title:
            return ModuleResult()
        url = f"https://www.toptal.com/{h}"
        snippet = f"Toptal: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="toptal_intel",
            title=f"Toptal: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "toptal", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def upwork_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Upwork freelancer profile og:title."""
        h = _h(seed)
        r = await client.get(f"https://www.upwork.com/freelancers/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Upwork", "| Upwork")
        if not title:
            return ModuleResult()
        url = f"https://www.upwork.com/freelancers/{h}"
        snippet = f"Upwork: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="upwork_intel",
            title=f"Upwork: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "upwork", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def fiverr_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Fiverr gig seller profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.fiverr.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Fiverr", "| Fiverr")
        if not title:
            return ModuleResult()
        url = f"https://www.fiverr.com/{h}"
        snippet = f"Fiverr: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="fiverr_deep_intel",
            title=f"Fiverr: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "fiverr", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def freelancer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Freelancer.com profile og:title."""
        h = _h(seed)
        r = await client.get(f"https://www.freelancer.com/u/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Freelancer", "| Freelancer", " - Freelancer.com")
        if not title:
            return ModuleResult()
        url = f"https://www.freelancer.com/u/{h}"
        snippet = f"Freelancer: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="freelancer_intel",
            title=f"Freelancer: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "freelancer", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def guru_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Guru freelance marketplace profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.guru.com/freelancers/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Guru", "| Guru", " - Guru.com")
        if not title:
            return ModuleResult()
        url = f"https://www.guru.com/freelancers/{h}"
        snippet = f"Guru: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="guru_intel",
            title=f"Guru: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "guru", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def people_per_hour_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PeoplePerHour freelancer profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.peopleperhour.com/freelancer/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | PeoplePerHour", "| PeoplePerHour", " - PeoplePerHour")
        if not title:
            return ModuleResult()
        url = f"https://www.peopleperhour.com/freelancer/{h}"
        snippet = f"PeoplePerHour: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="people_per_hour_intel",
            title=f"PeoplePerHour: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "peopleperhour", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def workmarket_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """WorkMarket (ADP) contractor profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.workmarket.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | WorkMarket", "| WorkMarket", " - WorkMarket")
        if not title:
            return ModuleResult()
        url = f"https://www.workmarket.com/{h}"
        snippet = f"WorkMarket: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="workmarket_intel",
            title=f"WorkMarket: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "workmarket", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def designs_99_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """99designs designer profile detection."""
        h = _h(seed)
        r = await client.get(f"https://99designs.com/profiles/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | 99designs", "| 99designs", " - 99designs")
        if not title:
            return ModuleResult()
        url = f"https://99designs.com/profiles/{h}"
        snippet = f"99designs: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="designs_99_intel",
            title=f"99designs: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "99designs", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

