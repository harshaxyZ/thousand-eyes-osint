"""Food, cooking, restaurant, and beverage platform intelligence.

Covers community platforms for food lovers, home cooks, restaurant reviewers,
and beverage enthusiasts: Yelp reviewer profiles, Zomato food journals,
AllRecipes cook profiles, Untappd beer check-ins, Vivino wine, BeerAdvocate,
RateBeer, OpenTable diner reviews, Food52, Serious Eats, Epicurious,
Cookpad, Tasting Table, Delish, and The Kitchn.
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
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def yelp_profile_intel(client: Client, seed: str) -> ModuleResult:
    """Yelp user reviewer profile: og:title + review count."""
    h = _h(seed)
    url = f"https://www.yelp.com/user_details?userid={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Yelp")
        if not title:
            return ModuleResult()
        snippet = f"Yelp reviewer: {title}"
        rev_m = re.search(r'([\d,]+)\s+Reviews?', r.text, re.I)
        if rev_m:
            snippet += f" — {rev_m.group(1)} reviews"
        return ModuleResult(findings=[Finding(
            kind="account", source="yelp_profile_intel",
            title=f"Yelp: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "yelp", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def zomato_intel(client: Client, seed: str) -> ModuleResult:
    """Zomato food blog / food journal profile."""
    h = _h(seed)
    url = f"https://www.zomato.com/{h}/foodjournal"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Zomato")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zomato_intel",
            title=f"Zomato: {title}",
            url=url, snippet=f"Zomato food journal: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zomato", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def opentable_intel(client: Client, seed: str) -> ModuleResult:
    """OpenTable diner reviews profile."""
    h = _h(seed)
    url = f"https://www.opentable.com/diner_reviews?rid={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | OpenTable")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="opentable_intel",
            title=f"OpenTable: {title}",
            url=url, snippet=f"OpenTable diner profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "opentable", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def allrecipes_intel(client: Client, seed: str) -> ModuleResult:
    """AllRecipes cook profile: og:title + recipe count."""
    h = _h(seed)
    url = f"https://www.allrecipes.com/cook/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Allrecipes")
        if not title:
            return ModuleResult()
        snippet = f"AllRecipes cook: {title}"
        rec_m = re.search(r'([\d,]+)\s+Recipes?', r.text, re.I)
        if rec_m:
            snippet += f" — {rec_m.group(1)} recipes"
        return ModuleResult(findings=[Finding(
            kind="account", source="allrecipes_intel",
            title=f"AllRecipes: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "allrecipes", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def food52_intel(client: Client, seed: str) -> ModuleResult:
    """Food52 community profile."""
    h = _h(seed)
    url = f"https://food52.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Food52", " | Food52")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="food52_intel",
            title=f"Food52: {title}",
            url=url, snippet=f"Food52 community profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "food52", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def seriouseats_intel(client: Client, seed: str) -> ModuleResult:
    """Serious Eats author profile."""
    h = _h(seed)
    url = f"https://www.seriouseats.com/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Serious Eats")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="seriouseats_intel",
            title=f"Serious Eats: {title}",
            url=url, snippet=f"Serious Eats author: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "seriouseats", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def epicurious_intel(client: Client, seed: str) -> ModuleResult:
    """Epicurious contributor profile."""
    h = _h(seed)
    url = f"https://www.epicurious.com/contributors/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Epicurious")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="epicurious_intel",
            title=f"Epicurious: {title}",
            url=url, snippet=f"Epicurious contributor: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "epicurious", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def cookpad_intel(client: Client, seed: str) -> ModuleResult:
    """Cookpad recipe user profile: og:title."""
    h = _h(seed)
    url = f"https://cookpad.com/en/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Cookpad")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="cookpad_intel",
            title=f"Cookpad: {title}",
            url=url, snippet=f"Cookpad recipe profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "cookpad", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def tasting_table_intel(client: Client, seed: str) -> ModuleResult:
    """Tasting Table writer profile."""
    h = _h(seed)
    url = f"https://www.tastingtable.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Tasting Table")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tasting_table_intel",
            title=f"Tasting Table: {title}",
            url=url, snippet=f"Tasting Table writer: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tasting_table", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def untappd_intel(client: Client, seed: str) -> ModuleResult:
    """Untappd beer check-in profile: og:title + check-in count."""
    h = _h(seed)
    url = f"https://untappd.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og_m = re.search(
            r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
            r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
            r.text, re.I,
        )
        if not og_m:
            return ModuleResult()
        display = (og_m.group(1) or og_m.group(2) or "").strip()
        display = re.sub(r"\s+on Untappd$", "", display, flags=re.I).strip()
        if not display:
            return ModuleResult()
        checkin_m = re.search(r'([\d,]+)\s+(?:Total\s+)?Beers?', r.text, re.I)
        snippet = f"Untappd: {display}"
        if checkin_m:
            snippet += f" — {checkin_m.group(1)} beers checked in"
        return ModuleResult(findings=[Finding(
            kind="account", source="untappd_intel",
            title=f"Untappd: {display}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "untappd", "value": h,
                  "url": url, "display_name": display},
        )])
    except Exception:
        return ModuleResult()


async def beeradvocate_intel(client: Client, seed: str) -> ModuleResult:
    """BeerAdvocate community member profile."""
    h = _h(seed)
    url = f"https://www.beeradvocate.com/community/members/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | BeerAdvocate")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="beeradvocate_intel",
            title=f"BeerAdvocate: {title}",
            url=url, snippet=f"BeerAdvocate member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "beeradvocate", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def ratebeer_intel(client: Client, seed: str) -> ModuleResult:
    """RateBeer user profile."""
    h = _h(seed)
    url = f"https://www.ratebeer.com/user/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - RateBeer")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ratebeer_intel",
            title=f"RateBeer: {title}",
            url=url, snippet=f"RateBeer user profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ratebeer", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def vivino_intel(client: Client, seed: str) -> ModuleResult:
    """Vivino wine community profile: og:title."""
    h = _h(seed)
    url = f"https://www.vivino.com/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Vivino")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vivino_intel",
            title=f"Vivino: {title}",
            url=url, snippet=f"Vivino wine profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vivino", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def delish_intel(client: Client, seed: str) -> ModuleResult:
    """Delish author/contributor profile."""
    h = _h(seed)
    url = f"https://www.delish.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Delish")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="delish_intel",
            title=f"Delish: {title}",
            url=url, snippet=f"Delish contributor: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "delish", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def kitchn_intel(client: Client, seed: str) -> ModuleResult:
    """The Kitchn author profile."""
    h = _h(seed)
    url = f"https://www.thekitchn.com/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | The Kitchn")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kitchn_intel",
            title=f"The Kitchn: {title}",
            url=url, snippet=f"The Kitchn author: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kitchn", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()
