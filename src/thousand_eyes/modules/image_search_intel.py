"""Reverse image search and photo metadata arms.

Checks image search platforms and photo exif metadata services
to link images back to their original owners.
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


async def google_images_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Images search for username/name."""
        h = _h(seed)
        query = h.replace("_", " ").replace("-", " ")
        url = f"https://www.google.com/search?q={query}+site%3Aphotos.google.com&tbm=isch"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for image count
        count_m = re.search(r'About\s+([\d,]+)\s+results', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = count_m.group(1).replace(",", "")
        snippet = f"Google Images: ~{count} results for '{query}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="google_images_intel",
            title=f"Google Images: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "image_search", "platform": "google_images",
                  "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def tineye_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TinEye reverse image search for image URLs."""
        h = _h(seed)
        # TinEye only works with image URLs — check if seed looks like one
        if not (h.endswith(".jpg") or h.endswith(".png") or h.endswith(".jpeg")
                or h.startswith("http")):
            return ModuleResult(skipped="tineye_intel: not an image URL")
        url = f"https://tineye.com/search?url={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+results?\s+from\s+(\d+)\s+(?:websites?|domains?)', r.text, re.I)
        if not count_m:
            return ModuleResult()
        snippet = f"TinEye: {count_m.group(1)} matches from {count_m.group(2)} websites"
        return ModuleResult(findings=[Finding(
            kind="account", source="tineye_intel",
            title=f"TinEye reverse image: {h[:50]}",
            url=url,
            snippet=snippet,
            evidence="image_search", tier=1,
            data={"class": "image_search", "platform": "tineye",
                  "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def yandex_images_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Yandex Images face search (excellent for facial recognition)."""
        h = _h(seed)
        if h.startswith("http") or h.endswith((".jpg", ".png", ".jpeg")):
            url = f"https://yandex.com/images/search?url={h}&rpt=imageview"
        else:
            query = h.replace("_", " ").replace("-", " ")
            url = f"https://yandex.com/images/search?text={query}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d+[\d\s,]+)\s+(?:images?|results?|answers?)', r.text, re.I)
        if not count_m:
            return ModuleResult()
        snippet = f"Yandex Images: {count_m.group(1).strip()} results for '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="yandex_images_intel",
            title=f"Yandex Images: {h}",
            url=url,
            snippet=snippet,
            evidence="image_search", tier=2,
            data={"class": "image_search", "platform": "yandex_images",
                  "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def bing_images_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bing Images search for username."""
        h = _h(seed)
        query = h.replace("_", " ").replace("-", " ")
        url = f"https://www.bing.com/images/search?q={query}&form=HDRSC2"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for results count
        count_m = re.search(r'(\d[\d,]+)\s+results?', r.text, re.I)
        if not count_m:
            return ModuleResult()
        snippet = f"Bing Images: {count_m.group(1)} results for '{query}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="bing_images_intel",
            title=f"Bing Images: {h}",
            url=url,
            snippet=snippet,
            evidence="image_search", tier=3,
            data={"class": "image_search", "platform": "bing_images",
                  "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def google_lens_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Lens - metadata extraction from public image URLs."""
        h = _h(seed)
        if not (h.startswith("http") or h.endswith((".jpg", ".png", ".jpeg"))):
            return ModuleResult(skipped="google_lens_intel: not an image URL")
        url = f"https://lens.google.com/uploadbyurl?url={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for matched pages
        match_m = re.search(r'(\d+)\s+(?:matches?|pages?)', r.text, re.I)
        if not match_m:
            return ModuleResult()
        snippet = f"Google Lens: {match_m.group(1)} matches for image"
        return ModuleResult(findings=[Finding(
            kind="account", source="google_lens_intel",
            title=f"Google Lens: {h[:50]}",
            url=url,
            snippet=snippet,
            evidence="image_search", tier=1,
            data={"class": "image_search", "platform": "google_lens",
                  "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def pimeyes_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PimEyes facial recognition reverse search."""
        h = _h(seed)
        if not (h.startswith("http") or h.endswith((".jpg", ".png", ".jpeg"))):
            return ModuleResult(skipped="pimeyes_intel: not an image URL")
        url = f"https://pimeyes.com/en"
        # PimEyes doesn't support direct URL — check if username has known photo
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Return the reference link
        snippet = f"PimEyes: facial recognition search available for {h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="pimeyes_intel",
            title=f"PimEyes: {h}",
            url=url,
            snippet=snippet,
            evidence="image_search", tier=2,
            data={"class": "image_search", "platform": "pimeyes",
                  "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

