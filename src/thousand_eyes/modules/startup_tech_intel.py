"""Startup, tech, and venture capital ecosystem arms.

Checks founder profiles, startup trackers, VC portfolios, and
tech news profiles — all public pages and APIs.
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
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def techcrunch_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TechCrunch author/contributor profile."""
        h = _h(seed)
        url = f"https://techcrunch.com/author/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | TechCrunch", " - TechCrunch")
        if not title or "techcrunch" in title.lower():
            return ModuleResult()
        # Count articles
        count_m = re.search(r'(\d+)\s+(?:posts?|articles?|stories)', r.text, re.I)
        snippet = f"TechCrunch author: {title}"
        if count_m:
            snippet += f" — {count_m.group(1)} articles"
        return ModuleResult(findings=[Finding(
            kind="account", source="techcrunch_intel",
            title=f"TechCrunch: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "techcrunch", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def ycombinator_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Y Combinator founder/alumni profile."""
        h = _h(seed)
        # Check YC founders directory
        url = f"https://www.ycombinator.com/people/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " | Y Combinator", " - YC")
            if title and "y combinator" not in title.lower():
                return ModuleResult(findings=[Finding(
                    kind="account", source="ycombinator_intel",
                    title=f"YC: {h}",
                    url=url,
                    snippet=f"Y Combinator founder: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "ycombinator", "value": h,
                          "url": url, "display_name": title,
                          "real_name": title if " " in title else ""},
                )])
        # Try company name
        company_url = f"https://www.ycombinator.com/companies/{h}"
        r2 = await client.get(company_url, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        title = _strip(_og(r2.text), " | Y Combinator", " - YC")
        if not title or "y combinator" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ycombinator_intel",
            title=f"YC company: {h}",
            url=company_url,
            snippet=f"Y Combinator startup: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ycombinator_company", "value": h,
                  "url": company_url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def f6s_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """F6S startup founder community profile."""
        h = _h(seed)
        url = f"https://www.f6s.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | F6S", " - F6S")
        if not title or "f6s" in title.lower():
            return ModuleResult()
        snippet = f"F6S founder: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="f6s_intel",
            title=f"F6S: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "f6s", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def startupschool_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Y Combinator Startup School profile."""
        h = _h(seed)
        url = f"https://www.startupschool.org/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Startup School", " - Startup School")
        if not title or "startup school" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="startupschool_intel",
            title=f"Startup School: {h}",
            url=url,
            snippet=f"YC Startup School: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "startup_school", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def founder_institute_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Founder Institute alumni profile."""
        h = _h(seed)
        url = f"https://fi.co/founder/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Founder Institute", " - FI")
        if not title or "founder institute" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="founder_institute_intel",
            title=f"Founder Institute: {h}",
            url=url,
            snippet=f"FI alumni: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "founder_institute", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def github_sponsors_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GitHub Sponsors profile with sponsor count."""
        h = _h(seed)
        url = f"https://github.com/sponsors/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Extract sponsor count from page
        sponsor_m = re.search(r'"sponsorCount"\s*:\s*(\d+)', r.text)
        if not sponsor_m:
            # Try og:title
            title = _strip(_og(r.text), " · GitHub Sponsors", " - GitHub")
            if not title or "github" in title.lower():
                return ModuleResult()
            snippet = f"GitHub Sponsors: {title}"
            return ModuleResult(findings=[Finding(
                kind="account", source="github_sponsors_deep_intel",
                title=f"GitHub Sponsors: {h}",
                url=url,
                snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "github_sponsors", "value": h,
                      "url": url},
            )])
        sponsor_count = int(sponsor_m.group(1))
        snippet = f"GitHub Sponsors: {h} — {sponsor_count} sponsors"
        return ModuleResult(findings=[Finding(
            kind="account", source="github_sponsors_deep_intel",
            title=f"GitHub Sponsors: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "github_sponsors", "value": h,
                  "url": url, "sponsor_count": sponsor_count},
        )])
    except Exception:
        return ModuleResult()

async def devpost_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """DevPost hackathon project profile."""
        h = _h(seed)
        url = f"https://devpost.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Devpost", " - Devpost")
        if not title or "devpost" in title.lower():
            return ModuleResult()
        # Count hackathons
        hack_m = re.search(r'(\d+)\s+(?:hackathon|project|submission)', r.text, re.I)
        snippet = f"DevPost: {title}"
        if hack_m:
            snippet += f" — {hack_m.group(1)} hackathons"
        return ModuleResult(findings=[Finding(
            kind="account", source="devpost_intel",
            title=f"DevPost: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "devpost", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def angel_co_startup_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AngelList/Wellfound startup company profile."""
        h = _h(seed)
        url = f"https://wellfound.com/company/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Wellfound", " - Wellfound", " | AngelList")
        if not title or title.lower() in ("wellfound", "angellist"):
            return ModuleResult()
        # Extract employee count
        emp_m = re.search(r'"employee_count"\s*:\s*"([^"]+)"', r.text)
        snippet = f"Wellfound company: {title}"
        if emp_m:
            snippet += f" — {emp_m.group(1)} employees"
        return ModuleResult(findings=[Finding(
            kind="account", source="angel_co_startup_intel",
            title=f"Wellfound: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wellfound_company", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

