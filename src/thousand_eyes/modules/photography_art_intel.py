"""Photography, visual art, and digital art platform arms."""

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


async def vsco_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """VSCO photo community profile."""
        h = _h(seed)
        r = await client.get(f"https://vsco.co/{h}/gallery", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | VSCO", " - VSCO")
        if not og:
            return ModuleResult()
        url = f"https://vsco.co/{h}/gallery"
        return ModuleResult(findings=[Finding(
            kind="account", source="vsco_deep_intel",
            title=f"VSCO: {og}",
            url=url, snippet=f"VSCO photo gallery: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vsco", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def unsplash_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Unsplash photographer profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.unsplash.com/users/{h}",
            headers={"Accept-Version": "v1", "Authorization": "Client-ID unsplash", **_UA}
        )
        if r.status_code != 200:
            # Try og:title fallback
            r2 = await client.get(f"https://unsplash.com/@{h}", headers=_UA)
            if r2.status_code != 200 or len(r2.text) < 500:
                return ModuleResult()
            og = _strip(_og(r2.text), " | Unsplash", " (@", " on Unsplash")
            if not og:
                return ModuleResult()
            url = f"https://unsplash.com/@{h}"
            return ModuleResult(findings=[Finding(
                kind="account", source="unsplash_deep_intel",
                title=f"Unsplash: {og}",
                url=url, snippet=f"Unsplash photographer: {og}",
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "unsplash", "value": h,
                      "url": url, "display_name": og},
            )])
        d = r.json() or {}
        name = d.get("name") or h
        username = d.get("username") or h
        photos = d.get("total_photos") or 0
        bio = (d.get("bio") or "")[:100]
        url = f"https://unsplash.com/@{username}"
        snippet = f"Unsplash: {name or username}"
        if photos:
            snippet += f" — {photos} photos"
        return ModuleResult(findings=[Finding(
            kind="account", source="unsplash_deep_intel",
            title=f"Unsplash: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "unsplash", "value": h,
                  "url": url, "display_name": name or username,
                  "total_photos": photos, "bio": bio},
        )])
    except Exception:
        return ModuleResult()

async def pexels_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pexels photographer profile."""
        h = _h(seed)
        r = await client.get(f"https://www.pexels.com/@{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on Pexels", " | Pexels")
        if not og:
            return ModuleResult()
        url = f"https://www.pexels.com/@{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="pexels_intel",
            title=f"Pexels: {og}",
            url=url, snippet=f"Pexels: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pexels", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def pixabay_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pixabay contributor photos."""
        h = _h(seed)
        r = await client.get(f"https://pixabay.com/users/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Pixabay", " - Pixabay")
        if not og:
            return ModuleResult()
        url = f"https://pixabay.com/users/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="pixabay_intel",
            title=f"Pixabay: {og}",
            url=url, snippet=f"Pixabay: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pixabay", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def artstation_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ArtStation artist portfolio (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://www.artstation.com/users/{h}/quick.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        full_name = d.get("full_name") or h
        username = d.get("username") or h
        headline = (d.get("headline") or "")[:100]
        location = d.get("location") or ""
        url = f"https://www.artstation.com/{username}"
        snippet = f"ArtStation: {full_name or username}"
        if headline:
            snippet += f" — {headline}"
        if location:
            snippet += f" / {location}"
        return ModuleResult(findings=[Finding(
            kind="account", source="artstation_deep_intel",
            title=f"ArtStation: {full_name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "artstation", "value": h,
                  "url": url, "display_name": full_name or username,
                  "real_name": full_name, "headline": headline, "location": location},
        )])
    except Exception:
        return ModuleResult()

async def behance_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Behance creative portfolio profile."""
        h = _h(seed)
        r = await client.get(f"https://www.behance.net/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on Behance", " | Behance")
        if not og:
            return ModuleResult()
        url = f"https://www.behance.net/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="behance_deep_intel",
            title=f"Behance: {og}",
            url=url, snippet=f"Behance: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "behance", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def society6_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Society6 artist shop."""
        h = _h(seed)
        r = await client.get(f"https://society6.com/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Society6", " - Society6")
        if not og:
            return ModuleResult()
        url = f"https://society6.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="society6_intel",
            title=f"Society6: {og}",
            url=url, snippet=f"Society6 art shop: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "society6", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def redbubble_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Redbubble artist shop."""
        h = _h(seed)
        r = await client.get(f"https://www.redbubble.com/people/{h}/shop", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Redbubble", " - Redbubble")
        if not og:
            return ModuleResult()
        url = f"https://www.redbubble.com/people/{h}/shop"
        return ModuleResult(findings=[Finding(
            kind="account", source="redbubble_intel",
            title=f"Redbubble: {og}",
            url=url, snippet=f"Redbubble: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "redbubble", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def teepublic_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TeePublic artist merch store."""
        h = _h(seed)
        r = await client.get(f"https://www.teepublic.com/user/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | TeePublic", " - TeePublic")
        if not og:
            return ModuleResult()
        url = f"https://www.teepublic.com/user/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="teepublic_intel",
            title=f"TeePublic: {og}",
            url=url, snippet=f"TeePublic: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "teepublic", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def threadless_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Threadless artist portfolio."""
        h = _h(seed)
        r = await client.get(f"https://www.threadless.com/@{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Threadless", " - Threadless")
        if not og:
            return ModuleResult()
        url = f"https://www.threadless.com/@{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="threadless_intel",
            title=f"Threadless: {og}",
            url=url, snippet=f"Threadless: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "threadless", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def shutterstock_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Shutterstock contributor portfolio."""
        h = _h(seed)
        r = await client.get(f"https://www.shutterstock.com/g/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Shutterstock", " | Shutterstock")
        if not og:
            return ModuleResult()
        url = f"https://www.shutterstock.com/g/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="shutterstock_deep_intel",
            title=f"Shutterstock: {og}",
            url=url, snippet=f"Shutterstock contributor: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "shutterstock", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def adobe_stock_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Adobe Stock contributor profile."""
        h = _h(seed)
        r = await client.get(f"https://stock.adobe.com/contributor/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Adobe Stock", " | Adobe Stock")
        if not og:
            return ModuleResult()
        url = f"https://stock.adobe.com/contributor/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="adobe_stock_intel",
            title=f"Adobe Stock: {og}",
            url=url, snippet=f"Adobe Stock contributor: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "adobe_stock", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def canva_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Canva design community."""
        h = _h(seed)
        r = await client.get(f"https://www.canva.com/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Canva", " - Canva")
        if not og:
            return ModuleResult()
        url = f"https://www.canva.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="canva_intel",
            title=f"Canva: {og}",
            url=url, snippet=f"Canva designer: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "canva", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def envato_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Envato Elements creator (ThemeForest/CodeCanyon)."""
        h = _h(seed)
        r = await client.get(f"https://themeforest.net/user/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on ThemeForest", " | ThemeForest")
        if not og:
            return ModuleResult()
        url = f"https://themeforest.net/user/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="envato_intel",
            title=f"ThemeForest: {og}",
            url=url, snippet=f"ThemeForest/Envato: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "envato", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

