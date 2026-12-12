"""Language learning platform intelligence.

Keyless og:title + 200/404 profile presence checks across 8 language learning platforms.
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


async def duolingo_social_intel(client: Client, seed: str) -> ModuleResult:
    """Duolingo — /profile/{h} og:title check (keyless JSON available too)."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="duolingo_social_intel: no handle")
    url = f"https://www.duolingo.com/profile/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "duolingo" not in title.lower()[:8]:
                return ModuleResult(findings=[_account("duolingo_social_intel", "Duolingo", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"duolingo_social_intel: no profile for {h}")


async def hellotalk_intel(client: Client, seed: str) -> ModuleResult:
    """HelloTalk — /p/{h} profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="hellotalk_intel: no handle")
    url = f"https://www.hellotalk.com/p/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "hellotalk" not in title.lower()[:9]:
                return ModuleResult(findings=[_account("hellotalk_intel", "HelloTalk", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"hellotalk_intel: no profile for {h}")


async def tandem_intel(client: Client, seed: str) -> ModuleResult:
    """Tandem — /profile/{h} og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="tandem_intel: no handle")
    url = f"https://www.tandem.net/profile/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "tandem" not in title.lower()[:6]:
                return ModuleResult(findings=[_account("tandem_intel", "Tandem", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"tandem_intel: no profile for {h}")


async def italki_intel(client: Client, seed: str) -> ModuleResult:
    """italki — /en/user/{h} profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="italki_intel: no handle")
    url = f"https://www.italki.com/en/user/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "italki" not in title.lower()[:6]:
                return ModuleResult(findings=[_account("italki_intel", "italki", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"italki_intel: no profile for {h}")


async def clozemaster_intel(client: Client, seed: str) -> ModuleResult:
    """Clozemaster — /players/{h} profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="clozemaster_intel: no handle")
    url = f"https://www.clozemaster.com/players/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "clozemaster" not in title.lower()[:11]:
                return ModuleResult(findings=[_account("clozemaster_intel", "Clozemaster", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"clozemaster_intel: no profile for {h}")


async def busuu_intel(client: Client, seed: str) -> ModuleResult:
    """Busuu — /en/member/{h} profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="busuu_intel: no handle")
    url = f"https://www.busuu.com/en/member/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "busuu" not in title.lower()[:5]:
                return ModuleResult(findings=[_account("busuu_intel", "Busuu", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"busuu_intel: no profile for {h}")


async def lingq_intel(client: Client, seed: str) -> ModuleResult:
    """LingQ — language learning profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="lingq_intel: no handle")
    url = f"https://www.lingq.com/en/learn/en/web/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "lingq" not in title.lower()[:4]:
                return ModuleResult(findings=[_account("lingq_intel", "LingQ", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"lingq_intel: no profile for {h}")


async def memrise_intel(client: Client, seed: str) -> ModuleResult:
    """Memrise — /user/{h}/ profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="memrise_intel: no handle")
    url = f"https://www.memrise.com/user/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "memrise" not in title.lower()[:7]:
                return ModuleResult(findings=[_account("memrise_intel", "Memrise", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"memrise_intel: no profile for {h}")
