"""Professional networking platform arm — Toptal, Hired, Contra, Malt, Coroflot, Designhill.

Freelance and professional networks often expose real names, hourly rates,
skill sets, and locations publicly.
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


async def toptal_profile(client: Client, seed: str) -> ModuleResult:
    """Toptal: elite freelancer network — og:title exposes developer/designer name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="toptal_profile: no handle")

    url = f"https://www.toptal.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Toptal", " - Toptal"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("toptal", "hire the top", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="toptal_profile",
            title=f"Toptal: {handle}",
            url=url,
            snippet=f"Toptal elite freelancer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "toptal_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def hired_profile(client: Client, seed: str) -> ModuleResult:
    """Hired.com: tech job marketplace — check for public candidate profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="hired_profile: no handle")

    url = f"https://hired.com/u/{handle}"
    try:
        r = await client.get(url)
        if r.status_code == 200:
            title = _og(r.text)
            for suf in [" | Hired", " - Hired"]:
                if suf.lower() in title.lower():
                    title = title[:title.lower().rfind(suf.lower())].strip()
            if not title:
                title = handle
            return ModuleResult(findings=[Finding(
                kind="account", source="hired_profile",
                title=f"Hired: {handle}",
                url=url,
                snippet=f"Hired.com tech job marketplace profile: {title}",
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "hired_profile",
                      "value": handle, "url": url, "display_name": title},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()


async def contra_profile(client: Client, seed: str) -> ModuleResult:
    """Contra: commission-free freelance platform — og:title exposes freelancer name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="contra_profile: no handle")

    url = f"https://contra.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Contra", " - Contra", " on Contra"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("contra", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="contra_profile",
            title=f"Contra: {handle}",
            url=url,
            snippet=f"Contra freelance profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "contra_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def malt_profile(client: Client, seed: str) -> ModuleResult:
    """Malt: European freelance marketplace — og:title exposes freelancer name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="malt_profile: no handle")

    url = f"https://www.malt.com/profile/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            # Try alternate URL structure
            url = f"https://www.malt.fr/profile/{handle}"
            r = await client.get(url)
            if r.status_code != 200:
                return ModuleResult()
        title = _og(r.text)
        for suf in [" | Malt", " - Malt"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("malt", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="malt_profile",
            title=f"Malt: {handle}",
            url=url,
            snippet=f"Malt European freelance profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "malt_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def coroflot_profile(client: Client, seed: str) -> ModuleResult:
    """Coroflot: design portfolio network — og:title exposes designer name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="coroflot_profile: no handle")

    url = f"https://www.coroflot.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Coroflot", " - Coroflot"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("coroflot", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="coroflot_profile",
            title=f"Coroflot: {handle}",
            url=url,
            snippet=f"Coroflot design portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "coroflot_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def designhill_designer(client: Client, seed: str) -> ModuleResult:
    """Designhill: graphic design marketplace — og:title exposes designer name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="designhill_designer: no handle")

    url = f"https://www.designhill.com/designers/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Designhill", " - Designhill"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("designhill", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="designhill_designer",
            title=f"Designhill: {handle}",
            url=url,
            snippet=f"Designhill graphic design profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "designhill_designer",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
