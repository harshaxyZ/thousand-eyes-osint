"""Writing and publishing platform arms.

Covers long-form writing communities, book tracking, literary platforms.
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


async def medium_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Medium writing profile — deep metadata extraction."""
    h = _h(seed)
    url = f"https://medium.com/@{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " – Medium", " - Medium")
    if not title or title.lower() in ("medium", ""):
        return ModuleResult()
    # Try to find bio/description
    desc_m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']{20,})["\']', r.text, re.I)
    snippet = f"Medium writer: {title}"
    if desc_m:
        snippet += f" — {desc_m.group(1)[:120]}"
    return ModuleResult(findings=[Finding(
        kind="account", source="medium_deep_intel",
        title=f"Medium: @{h}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "medium", "value": h,
              "url": url, "display_name": title,
              "real_name": title if " " in title else ""},
    )])


async def wattpad_intel(client: Client, seed: str) -> ModuleResult:
    """Wattpad fiction writing community profile."""
    h = _h(seed)
    url = f"https://www.wattpad.com/user/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " - Wattpad", " | Wattpad")
    if not title or title.lower() in ("wattpad", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="wattpad_intel",
        title=f"Wattpad: {h}",
        url=url,
        snippet=f"Wattpad fiction writer: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "wattpad", "value": h,
              "url": url, "display_name": title},
    )])


async def fanfiction_net_intel(client: Client, seed: str) -> ModuleResult:
    """FanFiction.Net author profile."""
    h = _h(seed)
    url = f"https://www.fanfiction.net/u/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | FanFiction", " - FanFiction.Net")
    if not title or title.lower() in ("fanfiction", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="fanfiction_net_intel",
        title=f"FanFiction.Net: {h}",
        url=url,
        snippet=f"FanFiction.Net author profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "fanfiction_net", "value": h,
              "url": url, "display_name": title},
    )])


async def ao3_intel(client: Client, seed: str) -> ModuleResult:
    """Archive of Our Own (AO3) fan fiction author profile."""
    h = _h(seed)
    url = f"https://archiveofourown.org/users/{h}/profile"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Archive of Our Own", " - AO3")
    if not title or title.lower() in ("ao3", "archive of our own", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="ao3_intel",
        title=f"AO3: {h}",
        url=url,
        snippet=f"Archive of Our Own author: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "ao3", "value": h,
              "url": url, "display_name": title},
    )])


async def scribblehub_intel(client: Client, seed: str) -> ModuleResult:
    """ScribbleHub web fiction author profile."""
    h = _h(seed)
    url = f"https://www.scribblehub.com/profile/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | ScribbleHub", " - ScribbleHub")
    if not title or title.lower() in ("scribblehub", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="scribblehub_intel",
        title=f"ScribbleHub: {h}",
        url=url,
        snippet=f"ScribbleHub fiction author: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "scribblehub", "value": h,
              "url": url, "display_name": title},
    )])


async def royal_road_intel(client: Client, seed: str) -> ModuleResult:
    """Royal Road web fiction platform author profile."""
    h = _h(seed)
    url = f"https://www.royalroad.com/profile/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Royal Road", " - Royal Road")
    if not title or title.lower() in ("royal road", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="royal_road_intel",
        title=f"RoyalRoad: {h}",
        url=url,
        snippet=f"Royal Road fiction author: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "royal_road", "value": h,
              "url": url, "display_name": title},
    )])


async def goodreads_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Goodreads book reader profile — deeper extraction."""
    h = _h(seed)
    url = f"https://www.goodreads.com/user/show/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " (Goodreads Author)", " | Goodreads")
    if not title or title.lower() in ("goodreads", ""):
        return ModuleResult()
    # Try to get books read count
    count_m = re.search(r'(\d+)\s*books?\s+read', r.text, re.I)
    snippet = f"Goodreads reader: {title}"
    if count_m:
        snippet += f" — {count_m.group(1)} books read"
    return ModuleResult(findings=[Finding(
        kind="account", source="goodreads_deep_intel",
        title=f"Goodreads: {h}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "goodreads", "value": h,
              "url": url, "display_name": title,
              "real_name": title if " " in title else ""},
    )])


async def librarything_intel(client: Client, seed: str) -> ModuleResult:
    """LibraryThing book cataloging profile."""
    h = _h(seed)
    url = f"https://www.librarything.com/profile/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "'s Library | LibraryThing", " | LibraryThing")
    if not title or title.lower() in ("librarything", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="librarything_intel",
        title=f"LibraryThing: {h}",
        url=url,
        snippet=f"LibraryThing book catalog: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "librarything", "value": h,
              "url": url, "display_name": title},
    )])


async def bookwyrm_intel(client: Client, seed: str) -> ModuleResult:
    """BookWyrm federated book community profile."""
    h = _h(seed)
    url = f"https://bookwyrm.social/user/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " on BookWyrm", " | BookWyrm")
    if not title or title.lower() in ("bookwyrm", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="bookwyrm_intel",
        title=f"BookWyrm: {h}",
        url=url,
        snippet=f"BookWyrm federated book community: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "bookwyrm", "value": h,
              "url": url, "display_name": title},
    )])
