"""Gig economy, freelance marketplaces, and on-demand work platform intelligence.

Freelancers and gig workers expose real names, skills, and rates through these platforms.

Arms:
  1.  upwork_intel          — Upwork freelancer profile (og:title: "Name | Upwork")
  2.  fiverr_intel          — Fiverr seller/gig profile (og:title)
  3.  freelancer_intel      — Freelancer.com profile (og:title)
  4.  guru_intel            — Guru.com freelancer profile (og:title)
  5.  99designs_intel       — 99designs designer profile (og:title)
  6.  designcrowd_intel     — DesignCrowd designer profile (og:title)
  7.  peopleperhour_intel   — PeoplePerHour freelancer profile (og:title)
  8.  envato_intel          — Envato Market author (og:title)
  9.  creative_market_intel — Creative Market shop (og:title)
  10. redbubble_intel       — Redbubble artist/shop (og:title)
  11. society6_intel        — Society6 artist shop (og:title)
  12. threadless_intel      — Threadless artist profile (og:title)
  13. zazzle_intel          — Zazzle designer/shop (og:title)
  14. etsy_intel            — Etsy shop (og:title)
  15. amazon_handmade_intel — Amazon Handmade artisan (og:title)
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
# 1. Upwork
# ---------------------------------------------------------------------------
async def upwork_intel(client: Client, seed: str) -> ModuleResult:
    """Upwork freelancer profile: og:title → real name + title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="upwork_intel: no handle")
    try:
        r = await client.get(f"https://www.upwork.com/freelancers/~{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Upwork")
    if not title or title.lower() in (h, "upwork"):
        return ModuleResult(error=f"upwork_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="upwork_intel",
        title=f"Upwork: @{h} → {title}",
        url=f"https://www.upwork.com/freelancers/~{h}",
        snippet=f"Upwork freelancer: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "upwork", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 2. Fiverr
# ---------------------------------------------------------------------------
async def fiverr_intel(client: Client, seed: str) -> ModuleResult:
    """Fiverr gig seller profile: og:title → display name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="fiverr_intel: no handle")
    try:
        r = await client.get(f"https://www.fiverr.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Fiverr")
    if not title or title.lower() in (h, "fiverr"):
        return ModuleResult(error=f"fiverr_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="fiverr_intel",
        title=f"Fiverr: @{h} → {title}",
        url=f"https://www.fiverr.com/{h}",
        snippet=f"Fiverr seller: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "fiverr", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 3. Freelancer.com
# ---------------------------------------------------------------------------
async def freelancer_intel(client: Client, seed: str) -> ModuleResult:
    """Freelancer.com profile: og:title → freelancer name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="freelancer_intel: no handle")
    try:
        r = await client.get(f"https://www.freelancer.com/u/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Freelancer")
    if not title or title.lower() in (h, "freelancer"):
        return ModuleResult(error=f"freelancer_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="freelancer_intel",
        title=f"Freelancer.com: @{h} → {title}",
        url=f"https://www.freelancer.com/u/{h}",
        snippet=f"Freelancer.com: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "freelancer_com", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 4. Guru.com
# ---------------------------------------------------------------------------
async def guru_intel(client: Client, seed: str) -> ModuleResult:
    """Guru.com freelancer profile: og:title → freelancer name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="guru_intel: no handle")
    try:
        r = await client.get(f"https://www.guru.com/freelancers/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Guru")
    if not title or title.lower() in (h, "guru"):
        return ModuleResult(error=f"guru_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="guru_intel",
        title=f"Guru.com: @{h} → {title}",
        url=f"https://www.guru.com/freelancers/{h}/",
        snippet=f"Guru.com freelancer: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "guru", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 5. 99designs
# ---------------------------------------------------------------------------
async def _99designs_intel(client: Client, seed: str) -> ModuleResult:
    """99designs designer profile: og:title → designer name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="99designs_intel: no handle")
    try:
        r = await client.get(f"https://99designs.com/designer/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | 99designs")
    if not title or title.lower() in (h, "99designs"):
        return ModuleResult(error=f"99designs_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="99designs_intel",
        title=f"99designs: @{h} → {title}",
        url=f"https://99designs.com/designer/{h}",
        snippet=f"99designs designer: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "99designs", "value": h, "real_name": title},
    )])


# Public name matching the registration key
async def designs99_intel(client: Client, seed: str) -> ModuleResult:
    return await _99designs_intel(client, seed)


# ---------------------------------------------------------------------------
# 6. DesignCrowd
# ---------------------------------------------------------------------------
async def designcrowd_intel(client: Client, seed: str) -> ModuleResult:
    """DesignCrowd designer profile: og:title → designer name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="designcrowd_intel: no handle")
    try:
        r = await client.get(f"https://www.designcrowd.com/designer/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | DesignCrowd", " - DesignCrowd")
    if not title or title.lower() in (h, "designcrowd"):
        return ModuleResult(error=f"designcrowd_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="designcrowd_intel",
        title=f"DesignCrowd: @{h} → {title}",
        url=f"https://www.designcrowd.com/designer/{h}",
        snippet=f"DesignCrowd designer: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "designcrowd", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 7. PeoplePerHour
# ---------------------------------------------------------------------------
async def peopleperhour_intel(client: Client, seed: str) -> ModuleResult:
    """PeoplePerHour freelancer profile: og:title → freelancer name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="peopleperhour_intel: no handle")
    try:
        r = await client.get(f"https://www.peopleperhour.com/freelancer/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | PeoplePerHour", " - PeoplePerHour")
    if not title or title.lower() in (h, "peopleperhour"):
        return ModuleResult(error=f"peopleperhour_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="peopleperhour_intel",
        title=f"PeoplePerHour: @{h} → {title}",
        url=f"https://www.peopleperhour.com/freelancer/{h}",
        snippet=f"PeoplePerHour freelancer: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "peopleperhour", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 8. Envato Market
# ---------------------------------------------------------------------------
async def envato_intel(client: Client, seed: str) -> ModuleResult:
    """Envato Market author profile: og:title → author name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="envato_intel: no handle")
    try:
        r = await client.get(f"https://www.envato.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Envato", " - Envato")
    if not title or title.lower() in (h, "envato"):
        return ModuleResult(error=f"envato_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="envato_intel",
        title=f"Envato: @{h} → {title}",
        url=f"https://www.envato.com/author/{h}",
        snippet=f"Envato author: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "envato", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 9. Creative Market
# ---------------------------------------------------------------------------
async def creative_market_intel(client: Client, seed: str) -> ModuleResult:
    """Creative Market shop: og:title → shop owner name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="creative_market_intel: no handle")
    try:
        r = await client.get(f"https://creativemarket.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Creative Market", " on Creative Market")
    if not title or title.lower() in (h, "creative market"):
        return ModuleResult(error=f"creative_market_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="creative_market_intel",
        title=f"Creative Market: @{h} → {title}",
        url=f"https://creativemarket.com/{h}",
        snippet=f"Creative Market shop: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "creative_market", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 10. Redbubble
# ---------------------------------------------------------------------------
async def redbubble_intel(client: Client, seed: str) -> ModuleResult:
    """Redbubble artist/shop: og:title → artist name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="redbubble_intel: no handle")
    try:
        r = await client.get(f"https://www.redbubble.com/people/{h}/shop", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Redbubble")
    if not title or title.lower() in (h, "redbubble"):
        return ModuleResult(error=f"redbubble_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="redbubble_intel",
        title=f"Redbubble: @{h} → {title}",
        url=f"https://www.redbubble.com/people/{h}/shop",
        snippet=f"Redbubble artist: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "redbubble", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 11. Society6
# ---------------------------------------------------------------------------
async def society6_intel(client: Client, seed: str) -> ModuleResult:
    """Society6 artist shop: og:title → artist name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="society6_intel: no handle")
    try:
        r = await client.get(f"https://society6.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " on Society6")
    if not title or title.lower() in (h, "society6"):
        return ModuleResult(error=f"society6_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="society6_intel",
        title=f"Society6: @{h} → {title}",
        url=f"https://society6.com/{h}",
        snippet=f"Society6 artist: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "society6", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 12. Threadless
# ---------------------------------------------------------------------------
async def threadless_intel(client: Client, seed: str) -> ModuleResult:
    """Threadless artist profile: og:title → artist name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="threadless_intel: no handle")
    try:
        r = await client.get(f"https://www.threadless.com/@{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Threadless", " on Threadless")
    if not title or title.lower() in (h, "threadless"):
        return ModuleResult(error=f"threadless_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="threadless_intel",
        title=f"Threadless: @{h} → {title}",
        url=f"https://www.threadless.com/@{h}",
        snippet=f"Threadless artist: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "threadless", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 13. Zazzle
# ---------------------------------------------------------------------------
async def zazzle_intel(client: Client, seed: str) -> ModuleResult:
    """Zazzle designer/shop: og:title → shop name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="zazzle_intel: no handle")
    try:
        r = await client.get(f"https://www.zazzle.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Zazzle")
    if not title or title.lower() in (h, "zazzle"):
        return ModuleResult(error=f"zazzle_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="zazzle_intel",
        title=f"Zazzle: @{h} → {title}",
        url=f"https://www.zazzle.com/{h}",
        snippet=f"Zazzle shop: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "zazzle", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 14. Etsy
# ---------------------------------------------------------------------------
async def etsy_intel(client: Client, seed: str) -> ModuleResult:
    """Etsy shop: og:title → shop owner name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="etsy_intel: no handle")
    try:
        r = await client.get(f"https://www.etsy.com/shop/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Etsy")
    if not title or title.lower() in (h, "etsy"):
        return ModuleResult(error=f"etsy_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="etsy_intel",
        title=f"Etsy: @{h} → {title}",
        url=f"https://www.etsy.com/shop/{h}",
        snippet=f"Etsy shop: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "etsy", "value": h, "real_name": title},
    )])


# ---------------------------------------------------------------------------
# 15. Amazon Handmade
# ---------------------------------------------------------------------------
async def amazon_handmade_intel(client: Client, seed: str) -> ModuleResult:
    """Amazon Handmade artisan shop: og:title → artisan name."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="amazon_handmade_intel: no handle")
    try:
        r = await client.get(f"https://www.amazon.com/handmade/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    title = _strip(_og(r.text), " | Amazon Handmade", ": Amazon.com")
    if not title or title.lower() in (h, "amazon"):
        return ModuleResult(error=f"amazon_handmade_intel: no data for @{h}")
    return ModuleResult(findings=[Finding(
        kind="identity", source="amazon_handmade_intel",
        title=f"Amazon Handmade: @{h} → {title}",
        url=f"https://www.amazon.com/handmade/{h}",
        snippet=f"Amazon Handmade artisan: handle={h} name={title}",
        evidence="page_check", tier=1,
        data={"class": "identity", "platform": "amazon_handmade", "value": h, "real_name": title},
    )])
