"""Freelance platform arms — Freelancer.com, DesignCrowd, ThemeForest/Envato,
Creative Market, Microverse, Working Not Working, CodeCanyon, GraphicRiver,
Envato Elements, SolidGigs, Truelancer, Hirable.

Freelance marketplaces often expose real names, skill tags, hourly rates,
portfolios, and completed project counts publicly.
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


async def freelancer_com_profile(client: Client, seed: str) -> ModuleResult:
    """Freelancer.com: world's largest freelance marketplace — og:title exposes real name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="freelancer_com_profile: no handle")

    url = f"https://www.freelancer.com/u/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Freelancer", "- Freelancer", "Freelancer.com")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="freelancer_com_profile",
            title=f"Freelancer.com: {handle}",
            url=url,
            snippet=f"Freelancer.com profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "freelancer_com", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def designcrowd_profile(client: Client, seed: str) -> ModuleResult:
    """DesignCrowd: design contest platform — og:title exposes designer name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="designcrowd_profile: no handle")

    url = f"https://www.designcrowd.com/designer/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| DesignCrowd", "- DesignCrowd", "DesignCrowd")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="designcrowd_profile",
            title=f"DesignCrowd: {handle}",
            url=url,
            snippet=f"DesignCrowd designer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "designcrowd", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def themeforest_profile(client: Client, seed: str) -> ModuleResult:
    """ThemeForest (Envato Market): WordPress theme & template marketplace — og:title reveals author name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="themeforest_profile: no handle")

    url = f"https://themeforest.net/user/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| ThemeForest", "- ThemeForest", "Envato Market")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="themeforest_profile",
            title=f"ThemeForest: {handle}",
            url=url,
            snippet=f"ThemeForest/Envato author profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "themeforest", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def creativemarket_profile(client: Client, seed: str) -> ModuleResult:
    """Creative Market: design asset marketplace — og:title exposes shop owner name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="creativemarket_profile: no handle")

    url = f"https://creativemarket.com/users/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Creative Market", "- Creative Market", "Creative Market")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="creativemarket_profile",
            title=f"Creative Market: {handle}",
            url=url,
            snippet=f"Creative Market shop/designer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "creativemarket", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def microverse_profile(client: Client, seed: str) -> ModuleResult:
    """Microverse: remote developer school — public portfolio exposes real name and stack."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="microverse_profile: no handle")

    url = f"https://www.microverse.org/portfolio/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Microverse", "- Microverse", "Microverse")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="microverse_profile",
            title=f"Microverse: {handle}",
            url=url,
            snippet=f"Microverse developer portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "microverse", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def workingnotworking_profile(client: Client, seed: str) -> ModuleResult:
    """Working Not Working: creative freelancer network — og:title exposes creative's name and specialty."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="workingnotworking_profile: no handle")

    url = f"https://workingnotworking.com/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Working Not Working", "- Working Not Working", "Working Not Working")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="workingnotworking_profile",
            title=f"Working Not Working: {handle}",
            url=url,
            snippet=f"Working Not Working creative freelancer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "workingnotworking", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def codecanyon_profile(client: Client, seed: str) -> ModuleResult:
    """CodeCanyon (Envato): code/plugin marketplace — og:title exposes developer/author name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="codecanyon_profile: no handle")

    url = f"https://codecanyon.net/user/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| CodeCanyon", "- CodeCanyon", "Envato Market")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="codecanyon_profile",
            title=f"CodeCanyon: {handle}",
            url=url,
            snippet=f"CodeCanyon/Envato developer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "codecanyon", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def graphicriver_profile(client: Client, seed: str) -> ModuleResult:
    """GraphicRiver (Envato): graphic design asset marketplace — og:title exposes designer name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="graphicriver_profile: no handle")

    url = f"https://graphicriver.net/user/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| GraphicRiver", "- GraphicRiver", "Envato Market")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="graphicriver_profile",
            title=f"GraphicRiver: {handle}",
            url=url,
            snippet=f"GraphicRiver/Envato designer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "graphicriver", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def envato_elements_profile(client: Client, seed: str) -> ModuleResult:
    """Envato Elements: subscription design asset platform — check for public author profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="envato_elements_profile: no handle")

    url = f"https://elements.envato.com/user/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Envato Elements", "- Envato Elements", "Envato Elements")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="envato_elements_profile",
            title=f"Envato Elements: {handle}",
            url=url,
            snippet=f"Envato Elements author profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "envato_elements", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def solidgigs_profile(client: Client, seed: str) -> ModuleResult:
    """SolidGigs: curated freelance job leads — check for public freelancer profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="solidgigs_profile: no handle")

    url = f"https://solidgigs.com/profile/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| SolidGigs", "- SolidGigs", "SolidGigs")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="solidgigs_profile",
            title=f"SolidGigs: {handle}",
            url=url,
            snippet=f"SolidGigs freelance profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "solidgigs", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def truelancer_profile(client: Client, seed: str) -> ModuleResult:
    """Truelancer: global freelance marketplace — og:title exposes freelancer name and category."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="truelancer_profile: no handle")

    url = f"https://www.truelancer.com/freelancer/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Truelancer", "- Truelancer", "Truelancer")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="truelancer_profile",
            title=f"Truelancer: {handle}",
            url=url,
            snippet=f"Truelancer freelance marketplace profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "truelancer", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def hirable_profile(client: Client, seed: str) -> ModuleResult:
    """Hirable: developer career platform — check for public candidate profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="hirable_profile: no handle")

    url = f"https://www.hirable.com/{handle}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code != 200:
            return ModuleResult()
        title = _clean(_og(r.text), "| Hirable", "- Hirable", "Hirable")
        if not title or title.lower() == handle.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="hirable_profile",
            title=f"Hirable: {handle}",
            url=url,
            snippet=f"Hirable developer career profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hirable", "value": handle, "url": url},
        )])
    except Exception:
        return ModuleResult()
