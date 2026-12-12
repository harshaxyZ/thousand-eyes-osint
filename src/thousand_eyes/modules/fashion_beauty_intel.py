"""Fashion and beauty platform intelligence.

Covers style-sharing, resale, and beauty community platforms.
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


# ---------------------------------------------------------------------------
# 1. Instagram fashion intel
# ---------------------------------------------------------------------------
async def instagram_fashion_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.instagram.com/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " • Instagram photos and videos", " (@" + h + ")", " on Instagram")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="instagram_fashion_intel",
        title=f"Instagram (fashion): {h}",
        url=url,
        snippet=f"Instagram profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "instagram", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 2. Pinterest fashion boards
# ---------------------------------------------------------------------------
async def pinterest_fashion_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.pinterest.com/{h}/boards/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Pinterest", " on Pinterest")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="pinterest_fashion_intel",
        title=f"Pinterest (fashion boards): {h}",
        url=url,
        snippet=f"Pinterest fashion boards: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "pinterest", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 3. Polyvore / archive.org
# ---------------------------------------------------------------------------
async def polyvore_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://web.archive.org/web/*/polyvore.com/user/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    if h.lower() not in r.text.lower():
        return ModuleResult()
    title = _strip(_og(r.text), " | Wayback Machine", " - Internet Archive")
    snippet = f"Polyvore archive mention for: {h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="polyvore_intel",
        title=f"Polyvore (archived): {h}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "polyvore", "value": h, "url": url},
    )])


# ---------------------------------------------------------------------------
# 4. LookBook.nu
# ---------------------------------------------------------------------------
async def lookbook_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://lookbook.nu/user/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " on LOOKBOOK", " | LOOKBOOK", " - LOOKBOOK")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="lookbook_intel",
        title=f"LookBook: {h}",
        url=url,
        snippet=f"LookBook profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "lookbook", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 5. Chicisimo
# ---------------------------------------------------------------------------
async def chicisimo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://chicisimo.com/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Chicisimo", " - Chicisimo")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="chicisimo_intel",
        title=f"Chicisimo: {h}",
        url=url,
        snippet=f"Chicisimo style profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "chicisimo", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 6. Fashiolista
# ---------------------------------------------------------------------------
async def fashiolista_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.fashiolista.com/profile/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Fashiolista", " - Fashiolista")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="fashiolista_intel",
        title=f"Fashiolista: {h}",
        url=url,
        snippet=f"Fashiolista profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "fashiolista", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 7. StyleWe
# ---------------------------------------------------------------------------
async def stylewe_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.stylewe.com/user/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | StyleWe", " - StyleWe")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="stylewe_intel",
        title=f"StyleWe: {h}",
        url=url,
        snippet=f"StyleWe profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "stylewe", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 8. Depop fashion
# ---------------------------------------------------------------------------
async def depop_fashion_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.depop.com/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Depop", " on Depop")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="depop_fashion_intel",
        title=f"Depop: {h}",
        url=url,
        snippet=f"Depop seller profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "depop", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 9. Vinted
# ---------------------------------------------------------------------------
async def vinted_fashion_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.vinted.com/member/{h}/items"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Vinted", " - Vinted")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="vinted_fashion_intel",
        title=f"Vinted: {h}",
        url=url,
        snippet=f"Vinted wardrobe: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "vinted", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 10. Poshmark
# ---------------------------------------------------------------------------
async def poshmark_fashion_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://poshmark.com/closet/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), "'s Closet | Poshmark", " | Poshmark", " - Poshmark")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="poshmark_fashion_intel",
        title=f"Poshmark: {h}",
        url=url,
        snippet=f"Poshmark closet: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "poshmark", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 11. Sephora Beauty Insider
# ---------------------------------------------------------------------------
async def sephora_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.sephora.com/profile/beautyInsider/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Sephora", " - Sephora")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="sephora_intel",
        title=f"Sephora Beauty Insider: {h}",
        url=url,
        snippet=f"Sephora profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "sephora", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 12. Beautylish
# ---------------------------------------------------------------------------
async def beautylish_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.beautylish.com/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Beautylish", " - Beautylish")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="beautylish_intel",
        title=f"Beautylish: {h}",
        url=url,
        snippet=f"Beautylish profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "beautylish", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 13. Influenster
# ---------------------------------------------------------------------------
async def influenster_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.influenster.com/profile/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Influenster", " - Influenster")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="influenster_intel",
        title=f"Influenster: {h}",
        url=url,
        snippet=f"Influenster review profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "influenster", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 14. BabelBeauty / BeautyTalk community
# ---------------------------------------------------------------------------
async def beautytalk_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    # BeautyTalk (Sephora community) profile search
    url = f"https://community.sephora.com/t5/user/viewprofilepage/user-id/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Sephora Beauty Insider Community", " - Sephora")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="beautytalk_intel",
        title=f"Sephora BeautyTalk Community: {h}",
        url=url,
        snippet=f"Sephora community profile: {title}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "beautytalk", "value": h,
              "url": url, "display_name": title},
    )])


# ---------------------------------------------------------------------------
# 15. Covet Fashion
# ---------------------------------------------------------------------------
async def covetfashion_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    # Covet Fashion community profiles are on their web portal
    url = f"https://www.covetfashion.com/game/profile/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Covet Fashion", " - Covet Fashion")
    if not title or h not in title.lower():
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="covetfashion_intel",
        title=f"Covet Fashion: {h}",
        url=url,
        snippet=f"Covet Fashion game profile: {title}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "covetfashion", "value": h,
              "url": url, "display_name": title},
    )])
