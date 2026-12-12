"""Lifestyle, fashion, beauty, and style platform arms."""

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


async def pinterest_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pinterest user profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://www.pinterest.com/{h}/",
            headers={"Accept": "text/html", **_UA}
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Try JSON data embedded in page
        json_m = re.search(r'"username"\s*:\s*"([^"]{2,60})".*?"full_name"\s*:\s*"([^"]{2,80})"', r.text)
        username = ""
        full_name = ""
        if json_m:
            username = json_m.group(1)
            full_name = json_m.group(2)
        if not username:
            og = _strip(_og(r.text), " | Pinterest")
            if not og:
                return ModuleResult()
            username = h
            full_name = og
        # Extract follower count
        follower_m = re.search(r'"follower_count"\s*:\s*(\d+)', r.text)
        followers = int(follower_m.group(1)) if follower_m else 0
        # Extract following count
        following_m = re.search(r'"following_count"\s*:\s*(\d+)', r.text)
        following = int(following_m.group(1)) if following_m else 0
        url = f"https://www.pinterest.com/{username}/"
        snippet = f"Pinterest: {full_name or username}"
        if followers:
            snippet += f" — {followers:,} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="pinterest_deep_intel",
            title=f"Pinterest: {full_name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pinterest", "value": h,
                  "url": url, "display_name": username, "real_name": full_name,
                  "followers": followers, "following": following},
        )])
    except Exception:
        return ModuleResult()

async def tumblr_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Tumblr blog (JSON oEmbed-like approach)."""
        h = _h(seed)
        r = await client.get(
            f"https://{h}.tumblr.com/",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " — Tumblr", " - Tumblr")
        if not og:
            return ModuleResult()
        # Extract post count if visible
        post_m = re.search(r'(\d+)\s+posts', r.text, re.I)
        posts = int(post_m.group(1)) if post_m else 0
        url = f"https://{h}.tumblr.com/"
        snippet = f"Tumblr: {og}"
        if posts:
            snippet += f" — {posts:,} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="tumblr_deep_intel",
            title=f"Tumblr: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tumblr", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def lookbook_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Lookbook.nu fashion hype community."""
        h = _h(seed)
        url = f"https://lookbook.nu/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on Lookbook", " | Lookbook")
        if not og:
            return ModuleResult()
        # Extract fans count
        fan_m = re.search(r'(\d+)\s+fans', r.text, re.I)
        fans = int(fan_m.group(1)) if fan_m else 0
        snippet = f"Lookbook: {og}"
        if fans:
            snippet += f" — {fans:,} fans"
        return ModuleResult(findings=[Finding(
            kind="account", source="lookbook_deep_intel",
            title=f"Lookbook: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lookbook", "value": h,
                  "url": url, "display_name": og, "fans": fans},
        )])
    except Exception:
        return ModuleResult()

async def polyvore_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Polyvore / 21 Buttons fashion profile."""
        h = _h(seed)
        url = f"https://www.21buttons.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on 21 Buttons", " | 21Buttons")
        if not og:
            return ModuleResult()
        snippet = f"21 Buttons: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="polyvore_intel",
            title=f"21 Buttons: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "21buttons", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def depop_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Depop fashion marketplace seller."""
        h = _h(seed)
        url = f"https://www.depop.com/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), "'s shop | Depop", " | Depop")
        if not og:
            return ModuleResult()
        # Extract item count
        item_m = re.search(r'(\d+)\s+items', r.text, re.I)
        items = int(item_m.group(1)) if item_m else 0
        snippet = f"Depop: {og}"
        if items:
            snippet += f" — {items} items"
        return ModuleResult(findings=[Finding(
            kind="account", source="depop_deep_intel",
            title=f"Depop: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "depop", "value": h,
                  "url": url, "display_name": og, "items": items},
        )])
    except Exception:
        return ModuleResult()

async def poshmark_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Poshmark fashion resale closet."""
        h = _h(seed)
        url = f"https://poshmark.com/closet/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), "'s Closet | Poshmark", " | Poshmark")
        if not og:
            return ModuleResult()
        # Extract follower count
        follower_m = re.search(r'"followers_count"\s*:\s*(\d+)', r.text)
        followers = int(follower_m.group(1)) if follower_m else 0
        snippet = f"Poshmark: {og}"
        if followers:
            snippet += f" — {followers:,} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="poshmark_deep_intel",
            title=f"Poshmark: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "poshmark", "value": h,
                  "url": url, "display_name": og, "followers": followers},
        )])
    except Exception:
        return ModuleResult()

async def vinted_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Vinted secondhand fashion profile."""
        h = _h(seed)
        url = f"https://www.vinted.com/member/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Vinted", " - Vinted")
        if not og:
            return ModuleResult()
        snippet = f"Vinted: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="vinted_deep_intel",
            title=f"Vinted: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vinted", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def sephora_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Sephora beauty community profile."""
        h = _h(seed)
        url = f"https://community.sephora.com/t5/user/viewprofilepage/user-id/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Sephora Community", " - Sephora")
        if not og:
            return ModuleResult()
        snippet = f"Sephora: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="sephora_intel",
            title=f"Sephora: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "sephora", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def ulta_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Ulta Beauty community."""
        h = _h(seed)
        url = f"https://community.ulta.com/t5/user/viewprofilepage/user-id/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Ulta Community", " - Ulta")
        if not og:
            return ModuleResult()
        snippet = f"Ulta: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="ulta_intel",
            title=f"Ulta: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "ulta", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def beautylish_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Beautylish makeup community."""
        h = _h(seed)
        url = f"https://www.beautylish.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Beautylish", " - Beautylish")
        if not og:
            return ModuleResult()
        snippet = f"Beautylish: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="beautylish_intel",
            title=f"Beautylish: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "beautylish", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def stylewe_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """StyleWe/Chicme fashion profile."""
        h = _h(seed)
        url = f"https://www.stylewe.com/member/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | StyleWe", " - StyleWe")
        if not og:
            return ModuleResult()
        snippet = f"StyleWe: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="stylewe_intel",
            title=f"StyleWe: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "stylewe", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def fashionbeans_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """FashionBeans men's fashion community."""
        h = _h(seed)
        url = f"https://www.fashionbeans.com/author/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | FashionBeans", " - FashionBeans")
        if not og:
            return ModuleResult()
        snippet = f"FashionBeans: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="fashionbeans_intel",
            title=f"FashionBeans: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "fashionbeans", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def coveteur_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Coveteur fashion/style community."""
        h = _h(seed)
        url = f"https://coveteur.com/author/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Coveteur", " - Coveteur")
        if not og:
            return ModuleResult()
        snippet = f"Coveteur: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="coveteur_intel",
            title=f"Coveteur: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "coveteur", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def hypebeast_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Hypebeast streetwear community profile."""
        h = _h(seed)
        url = f"https://hypebeast.com/author/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " — Hypebeast", " | Hypebeast")
        if not og:
            return ModuleResult()
        snippet = f"Hypebeast: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="hypebeast_intel",
            title=f"Hypebeast: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "hypebeast", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def stockx_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """StockX sneaker/streetwear seller profile."""
        h = _h(seed)
        url = f"https://stockx.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | StockX", " - StockX")
        if not og or og.lower() in ("stockx", ""):
            return ModuleResult()
        snippet = f"StockX: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="stockx_intel",
            title=f"StockX: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "stockx", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

