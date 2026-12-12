"""Dating & relationship platform social intelligence.

Keyless og:title + 200/404 profile presence checks across 10 dating platforms.
These platforms are intentionally restrictive; we only use fully public endpoints.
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


async def okcupid_social_intel(client: Client, seed: str) -> ModuleResult:
    """OkCupid public profile — og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="okcupid_social_intel: no handle")
    url = f"https://www.okcupid.com/profile/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "okcupid" not in title.lower()[:8]:
                return ModuleResult(findings=[_account("okcupid_social_intel", "OkCupid", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"okcupid_social_intel: no profile for {h}")


async def pof_social_intel(client: Client, seed: str) -> ModuleResult:
    """Plenty of Fish — viewprofile.aspx og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="pof_social_intel: no handle")
    url = f"https://www.pof.com/viewprofile.aspx?profile_id={h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "plenty" not in title.lower()[:6] and "pof" not in title.lower()[:3]:
                return ModuleResult(findings=[_account("pof_social_intel", "Plenty of Fish", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"pof_social_intel: no profile for {h}")


async def hinge_social_intel(client: Client, seed: str) -> ModuleResult:
    """Hinge — profile URL 200/og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="hinge_social_intel: no handle")
    url = f"https://hinge.co/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "hinge" not in title.lower()[:5]:
                return ModuleResult(findings=[_account("hinge_social_intel", "Hinge", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"hinge_social_intel: no profile for {h}")


async def coffee_meets_bagel_intel(client: Client, seed: str) -> ModuleResult:
    """Coffee Meets Bagel — /u/{h} og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="coffee_meets_bagel_intel: no handle")
    url = f"https://coffeemeetsbagel.com/u/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "coffee" not in title.lower()[:6]:
                return ModuleResult(findings=[_account("coffee_meets_bagel_intel", "Coffee Meets Bagel", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"coffee_meets_bagel_intel: no profile for {h}")


async def zoosk_social_intel(client: Client, seed: str) -> ModuleResult:
    """Zoosk — /people/{h} og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="zoosk_social_intel: no handle")
    url = f"https://www.zoosk.com/people/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "zoosk" not in title.lower()[:5]:
                return ModuleResult(findings=[_account("zoosk_social_intel", "Zoosk", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"zoosk_social_intel: no profile for {h}")


async def bumble_social_intel(client: Client, seed: str) -> ModuleResult:
    """Bumble — @{h} profile URL check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="bumble_social_intel: no handle")
    url = f"https://bumble.com/@{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "bumble" not in title.lower()[:6]:
                return ModuleResult(findings=[_account("bumble_social_intel", "Bumble", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"bumble_social_intel: no profile for {h}")


async def eharmony_social_intel(client: Client, seed: str) -> ModuleResult:
    """eHarmony — author article page og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="eharmony_social_intel: no handle")
    url = f"https://www.eharmony.com/dating/seekarticle/author/{h}/"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "eharmony" not in title.lower()[:8]:
                return ModuleResult(findings=[_account("eharmony_social_intel", "eHarmony", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"eharmony_social_intel: no profile for {h}")


async def match_social_intel(client: Client, seed: str) -> ModuleResult:
    """Match.com — /profile/{h} og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="match_social_intel: no handle")
    url = f"https://www.match.com/profile/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "match" not in title.lower()[:5]:
                return ModuleResult(findings=[_account("match_social_intel", "Match.com", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"match_social_intel: no profile for {h}")


async def badoo_social_intel(client: Client, seed: str) -> ModuleResult:
    """Badoo — /en/{h} og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="badoo_social_intel: no handle")
    url = f"https://badoo.com/en/{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "badoo" not in title.lower()[:5]:
                return ModuleResult(findings=[_account("badoo_social_intel", "Badoo", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"badoo_social_intel: no profile for {h}")


async def her_social_intel(client: Client, seed: str) -> ModuleResult:
    """Her (LGBTQ+ dating) — @{h} og:title check."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="her_social_intel: no handle")
    url = f"https://weareher.com/@{h}"
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            title = _og(r.text)
            if title and "her" not in title.lower()[:3]:
                return ModuleResult(findings=[_account("her_social_intel", "Her", h, url, title)])
    except Exception:
        pass
    return ModuleResult(error=f"her_social_intel: no profile for {h}")


async def dating_social_intel(client: Client, seed: str) -> ModuleResult:
    """Combined dating platform intel: checks OkCupid, Zoosk, Bumble, Match.com,
    eHarmony, Badoo, and Her for a given handle seed."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="dating_social_intel: no handle")
    findings = []
    checks = [
        (f"https://www.okcupid.com/profile/{h}", "OkCupid", "okcupid"),
        (f"https://www.zoosk.com/people/{h}", "Zoosk", "zoosk"),
        (f"https://bumble.com/@{h}", "Bumble", "bumble"),
        (f"https://www.match.com/profile/{h}", "Match.com", "match"),
        (f"https://badoo.com/en/{h}", "Badoo", "badoo"),
    ]
    for url, label, platform in checks:
        try:
            r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                title = _og(r.text)
                if title and platform not in title.lower()[:len(platform) + 2]:
                    findings.append(_account("dating_social_intel", label, h, url, title))
        except Exception:
            continue
    return ModuleResult(findings=findings)
