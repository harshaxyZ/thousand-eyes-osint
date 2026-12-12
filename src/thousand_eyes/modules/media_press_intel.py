"""Media and press platform intelligence.

Major journalism and media outlet author pages expose real identities via og:title.
Covers Medium publications, Muck Rack, and top-10 media site author profiles.

Platforms (all keyless, og:title + 200-check):
  1. Medium publications         → author display name
  2. Muck Rack journalist        → real name + beat
  3. Journalism.co.uk            → real name
  4. Columbia Journalism Review  → real name
  5. The Intercept author        → real name
  6. Vice author                 → real name
  7. BuzzFeed author             → real name
  8. Vox author                  → real name
  9. The Verge author            → real name
  10. TechCrunch author          → real name
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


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


async def medium_pub_intel(client: Client, seed: str) -> ModuleResult:
    """Medium publication or author page."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="medium_pub_intel: no handle")
    url = f"https://medium.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " – Medium", " - Medium", " | Medium")
    if not title or "medium" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="medium_pub_intel",
        title=f"Medium: @{h}",
        url=url,
        snippet=f"Medium profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "medium", "value": h, "url": url},
    )])


async def muck_rack_intel(client: Client, seed: str) -> ModuleResult:
    """Muck Rack journalist profile — real name + beat."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="muck_rack_intel: no handle")
    url = f"https://muckrack.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " — Muck Rack", " - Muck Rack", " | Muck Rack")
    if not title or "muck rack" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="muck_rack_intel",
        title=f"Muck Rack: @{h}",
        url=url,
        snippet=f"Muck Rack journalist: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "muck_rack", "value": h, "url": url},
    )])


async def journalism_co_uk_intel(client: Client, seed: str) -> ModuleResult:
    """Journalism.co.uk author profile."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="journalism_co_uk_intel: no handle")
    url = f"https://www.journalism.co.uk/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | Journalism.co.uk", " - Journalism.co.uk")
    if not title or "journalism" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="journalism_co_uk_intel",
        title=f"Journalism.co.uk: @{h}",
        url=url,
        snippet=f"Journalism.co.uk author: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "journalism_co_uk", "value": h, "url": url},
    )])


async def columbia_jr_intel(client: Client, seed: str) -> ModuleResult:
    """Columbia Journalism Review author page."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="columbia_jr_intel: no handle")
    url = f"https://cjr.org/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | CJR", " - CJR", " | Columbia Journalism Review")
    if not title or "journalism review" in title.lower() or "cjr" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="columbia_jr_intel",
        title=f"Columbia Journalism Review: @{h}",
        url=url,
        snippet=f"CJR author: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "columbia_journalism_review", "value": h, "url": url},
    )])


async def the_intercept_intel(client: Client, seed: str) -> ModuleResult:
    """The Intercept staff/author page."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="the_intercept_intel: no handle")
    url = f"https://theintercept.com/staff/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | The Intercept", " - The Intercept")
    if not title or "intercept" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="the_intercept_intel",
        title=f"The Intercept: @{h}",
        url=url,
        snippet=f"The Intercept staff: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "the_intercept", "value": h, "url": url},
    )])


async def vice_author_intel(client: Client, seed: str) -> ModuleResult:
    """Vice author page."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="vice_author_intel: no handle")
    url = f"https://www.vice.com/en/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | VICE", " - VICE", " | Vice", " - Vice")
    if not title or "vice" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="vice_author_intel",
        title=f"Vice: @{h}",
        url=url,
        snippet=f"Vice author: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "vice", "value": h, "url": url},
    )])


async def buzzfeed_author_intel(client: Client, seed: str) -> ModuleResult:
    """BuzzFeed author page."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="buzzfeed_author_intel: no handle")
    url = f"https://www.buzzfeed.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | BuzzFeed", " - BuzzFeed")
    if not title or "buzzfeed" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="buzzfeed_author_intel",
        title=f"BuzzFeed: @{h}",
        url=url,
        snippet=f"BuzzFeed author: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "buzzfeed", "value": h, "url": url},
    )])


async def vox_author_intel(client: Client, seed: str) -> ModuleResult:
    """Vox author page."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="vox_author_intel: no handle")
    url = f"https://www.vox.com/authors/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " - Vox", " | Vox")
    if not title or title.lower() == "vox":
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="vox_author_intel",
        title=f"Vox: @{h}",
        url=url,
        snippet=f"Vox author: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "vox", "value": h, "url": url},
    )])


async def verge_author_intel(client: Client, seed: str) -> ModuleResult:
    """The Verge author page."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="verge_author_intel: no handle")
    url = f"https://www.theverge.com/authors/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | The Verge", " - The Verge")
    if not title or "verge" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="verge_author_intel",
        title=f"The Verge: @{h}",
        url=url,
        snippet=f"The Verge author: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "the_verge", "value": h, "url": url},
    )])


async def techcrunch_author_intel(client: Client, seed: str) -> ModuleResult:
    """TechCrunch author page."""
    h = seed.strip().lstrip("@")
    if not h:
        return ModuleResult(skipped="techcrunch_author_intel: no handle")
    url = f"https://techcrunch.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 300:
        return ModuleResult()
    title = _strip(_og(r.text), " | TechCrunch", " - TechCrunch")
    if not title or "techcrunch" in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="techcrunch_author_intel",
        title=f"TechCrunch: @{h}",
        url=url,
        snippet=f"TechCrunch author: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "techcrunch", "value": h, "url": url},
    )])
