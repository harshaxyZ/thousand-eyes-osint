"""Arts, crafts, and creative platform intelligence.

Covers knitting/crochet communities, fabric printing, print-on-demand, and design tool platforms.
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
# 1. Ravelry (knitting / crochet)
# ---------------------------------------------------------------------------
async def ravelry_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.ravelry.com/people/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Ravelry", " | Ravelry", " - Ravelry")
        if not title or h not in title.lower():
            return ModuleResult()
        # Extract project count if visible
        proj_m = re.search(r'(\d+)\s+projects?', r.text, re.I)
        proj_count = int(proj_m.group(1)) if proj_m else 0
        snippet = f"Ravelry knitting/crochet profile: {title}"
        if proj_count:
            snippet += f" ({proj_count} projects)"
        return ModuleResult(findings=[Finding(
            kind="account", source="ravelry_intel",
            title=f"Ravelry: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ravelry", "value": h,
                  "url": url, "display_name": title,
                  "project_count": proj_count},
        )])


    # ---------------------------------------------------------------------------
    # 2. Craftsy / Bluprint
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def craftsy_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.craftsy.com/user/{h}/profile/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Craftsy", " - Craftsy", " | Bluprint")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="craftsy_intel",
            title=f"Craftsy: {h}",
            url=url,
            snippet=f"Craftsy/Bluprint profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "craftsy", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 3. Etsy shops
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def etsy_maker_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.etsy.com/shop/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Etsy", " - Etsy")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="etsy_maker_intel",
            title=f"Etsy Shop: {h}",
            url=url,
            snippet=f"Etsy shop: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "etsy", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 4. Spoonflower fabric design
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def spoonflower_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.spoonflower.com/profiles/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Spoonflower", " - Spoonflower")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="spoonflower_intel",
            title=f"Spoonflower: {h}",
            url=url,
            snippet=f"Spoonflower fabric design profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "spoonflower", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 5. Zazzle
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def zazzle_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.zazzle.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Zazzle", " - Zazzle")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zazzle_intel",
            title=f"Zazzle: {h}",
            url=url,
            snippet=f"Zazzle store: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zazzle", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 6. Redbubble
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def redbubble_maker_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.redbubble.com/people/{h}/works"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Redbubble", " - Redbubble")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="redbubble_maker_intel",
            title=f"Redbubble: {h}",
            url=url,
            snippet=f"Redbubble artist profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "redbubble", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 7. Society6
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def society6_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://society6.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "'s Art Prints | Society6", " | Society6", " - Society6")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="society6_intel",
            title=f"Society6: {h}",
            url=url,
            snippet=f"Society6 artist shop: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "society6", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 8. DeviantArt
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def deviantart_maker_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.deviantart.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | DeviantArt", " - DeviantArt")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="deviantart_maker_intel",
            title=f"DeviantArt: {h}",
            url=url,
            snippet=f"DeviantArt artist profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "deviantart", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 9. Artsy collector
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def artsy_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.artsy.net/collector/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Artsy", " - Artsy", " on Artsy")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="artsy_intel",
            title=f"Artsy Collector: {h}",
            url=url,
            snippet=f"Artsy collector profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "artsy", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 10. ArtStation
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def artstation_maker_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.artstation.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | ArtStation", " - ArtStation", " on ArtStation")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="artstation_maker_intel",
            title=f"ArtStation: {h}",
            url=url,
            snippet=f"ArtStation portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "artstation", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 11. Behance deep
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def behance_deep_maker_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.behance.net/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Behance", " | Behance", " - Behance")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="behance_deep_maker_intel",
            title=f"Behance: {h}",
            url=url,
            snippet=f"Behance portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "behance", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 12. Dribbble
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def dribbble_maker_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://dribbble.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Dribbble", " | Dribbble", " - Dribbble")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dribbble_maker_intel",
            title=f"Dribbble: {h}",
            url=url,
            snippet=f"Dribbble design portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "dribbble", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 13. Creative Fabrica
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def creativefabrica_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.creativefabrica.com/designer/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Creative Fabrica", " - Creative Fabrica")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="creativefabrica_intel",
            title=f"Creative Fabrica: {h}",
            url=url,
            snippet=f"Creative Fabrica designer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "creativefabrica", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 14. Cricut Design Space community
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def cricut_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://design.cricut.com/landing/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Cricut", " - Cricut Design Space")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="cricut_intel",
            title=f"Cricut Design Space: {h}",
            url=url,
            snippet=f"Cricut community profile: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "cricut", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 15. Silhouette Design community
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def silhouette_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.silhouetteamerica.com/member/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Silhouette America", " - Silhouette")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="silhouette_intel",
            title=f"Silhouette Design: {h}",
            url=url,
            snippet=f"Silhouette Design community profile: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "silhouette", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

