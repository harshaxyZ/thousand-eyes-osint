"""Parenting & family community platform intelligence.

Keyless og:title + 200/404 profile presence checks across 8 parenting platforms.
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


async def babycenter_intel(client: Client, seed: str) -> ModuleResult:
    """BabyCenter community — profile view og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="babycenter_intel: no handle")
    url = f"https://community.babycenter.com/profile/view/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "babycenter" not in title.lower()[:10]:
                return ModuleResult(findings=[_account("babycenter_intel", "BabyCenter", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"babycenter_intel: no profile for {h}")


async def whattoexpect_intel(client: Client, seed: str) -> ModuleResult:
    """What to Expect community — forums/account og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="whattoexpect_intel: no handle")
    url = f"https://community.whattoexpect.com/forums/account/{h}.html"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "what to expect" not in title.lower()[:13]:
                return ModuleResult(findings=[_account("whattoexpect_intel", "What to Expect", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"whattoexpect_intel: no profile for {h}")


async def thebump_intel(client: Client, seed: str) -> ModuleResult:
    """The Bump community — profile view og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="thebump_intel: no handle")
    url = f"https://community.thebump.com/profile/view/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "bump" not in title.lower()[:4]:
                return ModuleResult(findings=[_account("thebump_intel", "The Bump", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"thebump_intel: no profile for {h}")


async def netmums_intel(client: Client, seed: str) -> ModuleResult:
    """Netmums — coffeehouse profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="netmums_intel: no handle")
    url = f"https://www.netmums.com/coffeehouse/profile/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "netmums" not in title.lower()[:7]:
                return ModuleResult(findings=[_account("netmums_intel", "Netmums", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"netmums_intel: no profile for {h}")


async def mumsnet_intel(client: Client, seed: str) -> ModuleResult:
    """Mumsnet — talk/users profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="mumsnet_intel: no handle")
    url = f"https://www.mumsnet.com/talk/users/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "mumsnet" not in title.lower()[:7]:
                return ModuleResult(findings=[_account("mumsnet_intel", "Mumsnet", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"mumsnet_intel: no profile for {h}")


async def cafemom_intel(client: Client, seed: str) -> ModuleResult:
    """CafeMom — /{h} profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="cafemom_intel: no handle")
    url = f"https://cafemom.com/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "cafemom" not in title.lower()[:7]:
                return ModuleResult(findings=[_account("cafemom_intel", "CafeMom", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"cafemom_intel: no profile for {h}")


async def mothering_intel(client: Client, seed: str) -> ModuleResult:
    """Mothering.com community — members profile og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="mothering_intel: no handle")
    url = f"https://www.mothering.com/community/members/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "mothering" not in title.lower()[:9]:
                return ModuleResult(findings=[_account("mothering_intel", "Mothering", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"mothering_intel: no profile for {h}")


async def babble_intel(client: Client, seed: str) -> ModuleResult:
    """Babble — author page og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="babble_intel: no handle")
    url = f"https://www.babble.com/author/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "babble" not in title.lower()[:6]:
                return ModuleResult(findings=[_account("babble_intel", "Babble", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"babble_intel: no profile for {h}")


async def parenting_family_intel(client: Client, seed: str) -> ModuleResult:
    """Combined parenting/family platform intel: checks BabyCenter, WhatToExpect,
    TheBump, Netmums, and CafeMom for a given handle seed."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="parenting_family_intel: no handle")
    findings = []
    checks = [
        (f"https://community.babycenter.com/profile/view/{h}", "BabyCenter", "babycenter"),
        (f"https://www.whattoexpect.com/wom/profile/{h}", "WhatToExpect", "whattoexpect"),
        (f"https://forums.thebump.com/profile/{h}", "TheBump", "thebump"),
        (f"https://www.netmums.com/coffeehouse/members/{h}.html", "Netmums", "netmums"),
        (f"https://www.cafemom.com/profiles/{h}", "CafeMom", "cafemom"),
    ]
    for url, label, platform in checks:
        try:
            r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                title = _og(r.text)
                if title and platform not in title.lower()[:len(platform) + 2]:
                    findings.append(_account("parenting_family_intel", label, h, url, title))
        except Exception:
            continue
    return ModuleResult(findings=findings)
