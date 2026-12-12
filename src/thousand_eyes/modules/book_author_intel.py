"""Book-reader, fiction-writing, and indie-author platform intelligence — 13 arms.

Covers reading trackers (Goodreads, LibraryThing, Leafmarks), fiction-writing
communities (Wattpad, Royal Road, FanFiction.net, AO3, Inkitt, Tapas, Webtoon),
and self-publishing / author platforms (Amazon Author, Smashwords, Draft2Digital).

Note: scribd_intel is registered from opsec_exposure_intel.py.
      substack_deep_intel is registered from content_creator_intel.py.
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
        html,
        re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. goodreads_deep_intel
# ---------------------------------------------------------------------------
async def goodreads_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Goodreads reader/author profile."""
    h = _h(seed)
    url = f"https://www.goodreads.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Goodreads")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="goodreads_deep_intel",
            title=f"Goodreads: {og}",
            url=url, snippet=f"Goodreads reader/author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "goodreads", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. librarything_intel
# ---------------------------------------------------------------------------
async def librarything_intel(client: Client, seed: str) -> ModuleResult:
    """LibraryThing book catalogue profile."""
    h = _h(seed)
    url = f"https://www.librarything.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="librarything_intel",
            title=f"LibraryThing: {og}",
            url=url, snippet=f"LibraryThing catalogue: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "librarything", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. leafmarks_intel
# ---------------------------------------------------------------------------
async def leafmarks_intel(client: Client, seed: str) -> ModuleResult:
    """Leafmarks book tracker profile."""
    h = _h(seed)
    url = f"https://www.leafmarks.com/lm/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="leafmarks_intel",
            title=f"Leafmarks: {og}",
            url=url, snippet=f"Leafmarks book tracker: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "leafmarks", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. wattpad_deep_intel
# ---------------------------------------------------------------------------
async def wattpad_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Wattpad stories author profile."""
    h = _h(seed)
    url = f"https://www.wattpad.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Wattpad")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="wattpad_deep_intel",
            title=f"Wattpad: {og}",
            url=url, snippet=f"Wattpad stories: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "wattpad", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. royal_road_intel
# ---------------------------------------------------------------------------
async def royal_road_intel(client: Client, seed: str) -> ModuleResult:
    """Royal Road web-fiction author profile."""
    h = _h(seed)
    url = f"https://www.royalroad.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="royal_road_intel",
            title=f"Royal Road: {og}",
            url=url, snippet=f"Royal Road fiction author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "royal_road", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. fanfiction_net_intel
# ---------------------------------------------------------------------------
async def fanfiction_net_intel(client: Client, seed: str) -> ModuleResult:
    """FanFiction.net author profile."""
    h = _h(seed)
    url = f"https://www.fanfiction.net/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="fanfiction_net_intel",
            title=f"FanFiction.net: {og}",
            url=url, snippet=f"FanFiction.net author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "fanfiction_net", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. archiveofourown_intel
# ---------------------------------------------------------------------------
async def archiveofourown_intel(client: Client, seed: str) -> ModuleResult:
    """Archive of Our Own (AO3) author profile."""
    h = _h(seed)
    url = f"https://archiveofourown.org/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Archive of Our Own")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="archiveofourown_intel",
            title=f"AO3: {og}",
            url=url, snippet=f"Archive of Our Own author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "archiveofourown", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. inkitt_intel
# ---------------------------------------------------------------------------
async def inkitt_intel(client: Client, seed: str) -> ModuleResult:
    """Inkitt fiction author profile."""
    h = _h(seed)
    url = f"https://www.inkitt.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="inkitt_intel",
            title=f"Inkitt: {og}",
            url=url, snippet=f"Inkitt fiction author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "inkitt", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. tapas_intel
# ---------------------------------------------------------------------------
async def tapas_intel(client: Client, seed: str) -> ModuleResult:
    """Tapas comics/stories creator profile."""
    h = _h(seed)
    url = f"https://tapas.io/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Tapas")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tapas_intel",
            title=f"Tapas: {og}",
            url=url, snippet=f"Tapas comics/stories creator: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "tapas", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. webtoons_intel
# ---------------------------------------------------------------------------
async def webtoons_intel(client: Client, seed: str) -> ModuleResult:
    """Webtoon Canvas creator profile."""
    h = _h(seed)
    url = f"https://www.webtoons.com/en/author-info?authorNo={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="webtoons_intel",
            title=f"Webtoon: {og}",
            url=url, snippet=f"Webtoon canvas creator: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "webtoons", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. amazon_author_intel
# ---------------------------------------------------------------------------
async def amazon_author_intel(client: Client, seed: str) -> ModuleResult:
    """Amazon Author Central page."""
    h = _h(seed)
    url = f"https://www.amazon.com/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Amazon.com")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="amazon_author_intel",
            title=f"Amazon Author: {og}",
            url=url, snippet=f"Amazon author page: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "amazon_author", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. smashwords_intel
# ---------------------------------------------------------------------------
async def smashwords_intel(client: Client, seed: str) -> ModuleResult:
    """Smashwords indie publisher profile."""
    h = _h(seed)
    url = f"https://www.smashwords.com/profile/view/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="smashwords_intel",
            title=f"Smashwords: {og}",
            url=url, snippet=f"Smashwords indie publisher: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "smashwords", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. draft2digital_intel
# ---------------------------------------------------------------------------
async def draft2digital_intel(client: Client, seed: str) -> ModuleResult:
    """Draft2Digital indie author profile."""
    h = _h(seed)
    url = f"https://www.draft2digital.com/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="draft2digital_intel",
            title=f"Draft2Digital: {og}",
            url=url, snippet=f"Draft2Digital indie author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "draft2digital", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()
