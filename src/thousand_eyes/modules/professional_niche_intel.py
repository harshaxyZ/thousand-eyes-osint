"""Professional niche networking and tech media intelligence.

Covers 15 niche professional networking platforms, alumni networks,
and industry-specific communities:

  1.  XING — European professional network
  2.  Viadeo — French professional network
  3.  Alignable — small-business peer network
  4.  Bark.com — expert marketplace (professional variant)
  5.  Experts Exchange — IT Q&A community
  6.  CodeProject — developer articles and community
  7.  DZone — tech author profiles
  8.  InfoQ — tech news contributor profiles
  9.  TechRepublic — author profiles
 10.  Smashing Magazine — author profiles
 11.  CSS-Tricks — author profiles
 12.  UX Collective (uxdesign.cc) — Medium publication author
 13.  Product Hunt — maker profiles (deep variant)
 14.  Indie Hackers — founder/entrepreneur profiles
 15.  BetaList — startup founder profiles
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)


def _h(seed: str) -> str:
    h = seed.strip().lstrip("@")
    if "@" in h:
        h = h.split("@")[0]
    return h


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']{2,120})["\']',
        html, re.I,
    )
    if not m:
        m = re.search(
            r'<meta[^>]+content=["\']([^"\']{2,120})["\'][^>]+property=["\']og:title["\']',
            html, re.I,
        )
    return m.group(1).strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        if title.lower().endswith(suf.lower()):
            title = title[: -len(suf)].strip().strip("-–|").strip()
    return title


async def xing_intel(client: Client, seed: str) -> ModuleResult:
    """XING European professional network profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="xing_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.xing.com/profile/{h}",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Xing", " – XING", " | XING")
            if title and title.lower() not in {h.lower(), "xing", "login"}:
                findings.append(Finding(
                    kind="account", source="xing_intel",
                    title=f"XING: {title}",
                    url=f"https://www.xing.com/profile/{h}",
                    snippet=f"XING og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "xing"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def viadeo_intel(client: Client, seed: str) -> ModuleResult:
    """Viadeo French professional network profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="viadeo_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.viadeo.com/p/{h}",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Viadeo", " - Viadeo")
            if title and title.lower() not in {h.lower(), "viadeo"}:
                findings.append(Finding(
                    kind="account", source="viadeo_intel",
                    title=f"Viadeo: {title}",
                    url=f"https://www.viadeo.com/p/{h}",
                    snippet=f"Viadeo og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "viadeo"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def alignable_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Alignable small-business peer network profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="alignable_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.alignable.com/member-{h}",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Alignable", " | Alignable")
            if title and title.lower() not in {h.lower(), "alignable"}:
                findings.append(Finding(
                    kind="account", source="alignable_deep_intel",
                    title=f"Alignable: {title}",
                    url=f"https://www.alignable.com/member-{h}",
                    snippet=f"Alignable og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "alignable"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def bark_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Bark.com expert marketplace professional profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="bark_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.bark.com/en/gb/professional/{h}/",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Bark", " - Bark.com")
            if title and title.lower() not in {h.lower(), "bark"}:
                findings.append(Finding(
                    kind="account", source="bark_deep_intel",
                    title=f"Bark.com: {title}",
                    url=f"https://www.bark.com/en/gb/professional/{h}/",
                    snippet=f"Bark.com og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "bark"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def experts_exchange_intel(client: Client, seed: str) -> ModuleResult:
    """Experts Exchange IT Q&A community member profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="experts_exchange_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.experts-exchange.com/members/{h}/",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Experts Exchange", " - Experts Exchange")
            if title and title.lower() not in {h.lower(), "experts exchange", "experts-exchange"}:
                findings.append(Finding(
                    kind="account", source="experts_exchange_intel",
                    title=f"Experts Exchange: {title}",
                    url=f"https://www.experts-exchange.com/members/{h}/",
                    snippet=f"Experts Exchange og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "experts_exchange"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def codeproject_intel(client: Client, seed: str) -> ModuleResult:
    """CodeProject developer articles and community profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="codeproject_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.codeproject.com/Members/{h}",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " - CodeProject", " | CodeProject")
            if title and title.lower() not in {h.lower(), "codeproject"}:
                findings.append(Finding(
                    kind="account", source="codeproject_intel",
                    title=f"CodeProject: {title}",
                    url=f"https://www.codeproject.com/Members/{h}",
                    snippet=f"CodeProject og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "codeproject"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def dzone_intel(client: Client, seed: str) -> ModuleResult:
    """DZone tech author profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="dzone_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://dzone.com/users/{h}",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | DZone", " - DZone")
            if title and title.lower() not in {h.lower(), "dzone"}:
                findings.append(Finding(
                    kind="account", source="dzone_intel",
                    title=f"DZone: {title}",
                    url=f"https://dzone.com/users/{h}",
                    snippet=f"DZone og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "dzone"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def infoq_intel(client: Client, seed: str) -> ModuleResult:
    """InfoQ tech news contributor profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="infoq_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.infoq.com/profile/{h}/",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | InfoQ", " - InfoQ")
            if title and title.lower() not in {h.lower(), "infoq"}:
                findings.append(Finding(
                    kind="account", source="infoq_intel",
                    title=f"InfoQ: {title}",
                    url=f"https://www.infoq.com/profile/{h}/",
                    snippet=f"InfoQ og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "infoq"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def techrepublic_intel(client: Client, seed: str) -> ModuleResult:
    """TechRepublic author profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="techrepublic_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.techrepublic.com/profile/{h}/",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | TechRepublic", " - TechRepublic")
            if title and title.lower() not in {h.lower(), "techrepublic"}:
                findings.append(Finding(
                    kind="account", source="techrepublic_intel",
                    title=f"TechRepublic: {title}",
                    url=f"https://www.techrepublic.com/profile/{h}/",
                    snippet=f"TechRepublic og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "techrepublic"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def smashing_magazine_intel(client: Client, seed: str) -> ModuleResult:
    """Smashing Magazine author profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="smashing_magazine_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.smashingmagazine.com/author/{h}/",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Smashing Magazine", " - Smashing Magazine")
            if title and title.lower() not in {h.lower(), "smashing magazine"}:
                findings.append(Finding(
                    kind="account", source="smashing_magazine_intel",
                    title=f"Smashing Magazine: {title}",
                    url=f"https://www.smashingmagazine.com/author/{h}/",
                    snippet=f"Smashing Magazine og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "smashing_magazine"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def css_tricks_intel(client: Client, seed: str) -> ModuleResult:
    """CSS-Tricks author profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="css_tricks_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://css-tricks.com/author/{h}/",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " - CSS-Tricks", " | CSS-Tricks")
            if title and title.lower() not in {h.lower(), "css-tricks"}:
                findings.append(Finding(
                    kind="account", source="css_tricks_intel",
                    title=f"CSS-Tricks: {title}",
                    url=f"https://css-tricks.com/author/{h}/",
                    snippet=f"CSS-Tricks og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "css_tricks"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def uxdesign_intel(client: Client, seed: str) -> ModuleResult:
    """UX Collective (uxdesign.cc) Medium publication author profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="uxdesign_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://uxdesign.cc/@{h}",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(
                _og(r.text),
                " – UX Collective", " - UX Collective", " | UX Collective",
            )
            if title and title.lower() not in {h.lower(), "ux collective"}:
                findings.append(Finding(
                    kind="account", source="uxdesign_intel",
                    title=f"UX Collective: {title}",
                    url=f"https://uxdesign.cc/@{h}",
                    snippet=f"UX Collective og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "uxdesign"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def product_hunt_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Product Hunt maker profile (deep variant)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="product_hunt_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.producthunt.com/@{h}",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Product Hunt", " | Product Hunt")
            if title and title.lower() not in {h.lower(), "product hunt"}:
                findings.append(Finding(
                    kind="account", source="product_hunt_deep_intel",
                    title=f"Product Hunt: {title}",
                    url=f"https://www.producthunt.com/@{h}",
                    snippet=f"Product Hunt og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "product_hunt"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def indie_hackers_intel(client: Client, seed: str) -> ModuleResult:
    """Indie Hackers founder/entrepreneur profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="indie_hackers_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://www.indiehackers.com/{h}",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Indie Hackers", " | Indie Hackers")
            if title and title.lower() not in {h.lower(), "indie hackers"}:
                findings.append(Finding(
                    kind="account", source="indie_hackers_intel",
                    title=f"Indie Hackers: {title}",
                    url=f"https://www.indiehackers.com/{h}",
                    snippet=f"Indie Hackers og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "indie_hackers"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def betalist_intel(client: Client, seed: str) -> ModuleResult:
    """BetaList startup founder profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="betalist_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            f"https://betalist.com/u/{h}",
            headers={"User-Agent": _UA},
        )
        if r.status_code == 200:
            title = _strip(_og(r.text), " - BetaList", " | BetaList")
            if title and title.lower() not in {h.lower(), "betalist"}:
                findings.append(Finding(
                    kind="account", source="betalist_intel",
                    title=f"BetaList: {title}",
                    url=f"https://betalist.com/u/{h}",
                    snippet=f"BetaList og:title={title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "betalist"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)
