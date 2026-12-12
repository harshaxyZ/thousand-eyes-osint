"""Pet & animal platform intelligence.

Keyless og:title + 200/404 profile presence checks across 8 pet-focused platforms.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_OG_TITLE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']{2,120})["\']', re.I)


def _og(html: str) -> str:
    m = _OG_TITLE.search(html)
    return m.group(1).strip() if m else ""


def _account(source: str, platform: str, h: str, url: str, title: str) -> Finding:
    return Finding(
        kind="account", source=source,
        title=f"{platform}: {title[:80]}" if title else f"{platform} profile",
        url=url,
        snippet=f"{platform} profile found for handle '{h}'" + (f": {title}" if title else ""),
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": platform.lower().replace(" ", "_"),
              "value": h, "url": url},
    )


async def rover_intel(client: Client, seed: str) -> ModuleResult:
    """Rover.com — dog sitter/walker profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="rover_intel: no handle")
    url = f"https://www.rover.com/sit/dog/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "rover" not in title.lower()[:5]:
                return ModuleResult(findings=[_account("rover_intel", "Rover", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"rover_intel: no profile for {h}")


async def petfinder_intel(client: Client, seed: str) -> ModuleResult:
    """Petfinder — adopter/user profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="petfinder_intel: no handle")
    url = f"https://www.petfinder.com/user/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "petfinder" not in title.lower()[:9]:
                return ModuleResult(findings=[_account("petfinder_intel", "Petfinder", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"petfinder_intel: no profile for {h}")


async def thecatsite_intel(client: Client, seed: str) -> ModuleResult:
    """TheCatSite forums — member profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="thecatsite_intel: no handle")
    url = f"https://www.thecatsite.com/members/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "cat" not in title.lower()[:3]:
                return ModuleResult(findings=[_account("thecatsite_intel", "TheCatSite", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"thecatsite_intel: no profile for {h}")


async def bringfido_intel(client: Client, seed: str) -> ModuleResult:
    """BringFido — pet-travel user profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="bringfido_intel: no handle")
    url = f"https://www.bringfido.com/user/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "bringfido" not in title.lower()[:9]:
                return ModuleResult(findings=[_account("bringfido_intel", "BringFido", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"bringfido_intel: no profile for {h}")


async def dogforum_intel(client: Client, seed: str) -> ModuleResult:
    """DogForum.com — member profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="dogforum_intel: no handle")
    url = f"https://www.dogforum.com/members/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "dogforum" not in title.lower()[:8]:
                return ModuleResult(findings=[_account("dogforum_intel", "DogForum", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"dogforum_intel: no profile for {h}")


async def akc_intel(client: Client, seed: str) -> ModuleResult:
    """American Kennel Club (AKC) Marketplace — breeder page og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="akc_intel: no handle")
    url = f"https://marketplace.akc.org/breeder/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "akc" not in title.lower()[:3]:
                return ModuleResult(findings=[_account("akc_intel", "AKC Marketplace", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"akc_intel: no profile for {h}")


async def petcoach_intel(client: Client, seed: str) -> ModuleResult:
    """PetCoach — expert profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="petcoach_intel: no handle")
    url = f"https://www.petcoach.co/experts/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "petcoach" not in title.lower()[:8]:
                return ModuleResult(findings=[_account("petcoach_intel", "PetCoach", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"petcoach_intel: no profile for {h}")


async def petmd_intel(client: Client, seed: str) -> ModuleResult:
    """PetMD — author page og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="petmd_intel: no handle")
    url = f"https://www.petmd.com/author/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "petmd" not in title.lower()[:5]:
                return ModuleResult(findings=[_account("petmd_intel", "PetMD", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"petmd_intel: no profile for {h}")
