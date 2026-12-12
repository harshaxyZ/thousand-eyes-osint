"""Photography and visual creative platform arms.

Covers photography communities, stock image sites, visual portfolios.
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


async def five_hundred_px_intel(client: Client, seed: str) -> ModuleResult:
    """500px photography portfolio (JSON API)."""
    h = _h(seed)
    r = await client.get(
        f"https://api.500px.com/v1/users/show?username={h}",
        headers={"Accept": "application/json"}
    )
    if r.status_code != 200:
        return ModuleResult()
    d = r.json() or {}
    user = d.get("user") or {}
    if not user:
        return ModuleResult()
    name = user.get("fullname") or user.get("username") or h
    username = user.get("username") or h
    photos = user.get("photos_count", 0)
    followers = user.get("followers_count", 0)
    url = f"https://500px.com/p/{username}"
    snippet = f"500px photographer: {name}"
    if photos:
        snippet += f" — {photos} photos"
    if followers:
        snippet += f", {followers} followers"
    return ModuleResult(findings=[Finding(
        kind="account", source="five_hundred_px_intel",
        title=f"500px: {username}",
        url=url,
        snippet=snippet,
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "500px", "value": username,
              "url": url, "display_name": name,
              "real_name": name if " " in name else ""},
    )])


async def flickr_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Flickr photography community profile."""
    h = _h(seed)
    url = f"https://www.flickr.com/people/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | Flickr", " on Flickr")
    if not title or title.lower() in ("flickr", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="flickr_deep_intel",
        title=f"Flickr: {h}",
        url=url,
        snippet=f"Flickr photography profile: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "flickr", "value": h,
              "url": url, "display_name": title,
              "real_name": title if " " in title else ""},
    )])


async def unsplash_intel(client: Client, seed: str) -> ModuleResult:
    """Unsplash stock photography profile."""
    h = _h(seed)
    url = f"https://unsplash.com/@{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " (@{h})", " | Unsplash", " - Unsplash")
    if not title or title.lower() in ("unsplash", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="unsplash_intel",
        title=f"Unsplash: @{h}",
        url=url,
        snippet=f"Unsplash photographer: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "unsplash", "value": h,
              "url": url, "display_name": title,
              "real_name": title if " " in title else ""},
    )])


async def pixabay_intel(client: Client, seed: str) -> ModuleResult:
    """Pixabay stock image contributor profile."""
    h = _h(seed)
    url = f"https://pixabay.com/users/{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " - Pixabay", " | Pixabay")
    if not title or title.lower() in ("pixabay", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="pixabay_intel",
        title=f"Pixabay: {h}",
        url=url,
        snippet=f"Pixabay image contributor: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "pixabay", "value": h,
              "url": url, "display_name": title},
    )])


async def pexels_intel(client: Client, seed: str) -> ModuleResult:
    """Pexels stock photo contributor profile."""
    h = _h(seed)
    url = f"https://www.pexels.com/@{h}/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " - Pexels", " | Pexels")
    if not title or title.lower() in ("pexels", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="pexels_intel",
        title=f"Pexels: {h}",
        url=url,
        snippet=f"Pexels stock photo contributor: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "pexels", "value": h,
              "url": url, "display_name": title},
    )])


async def viewbug_intel(client: Client, seed: str) -> ModuleResult:
    """ViewBug photography contest community."""
    h = _h(seed)
    url = f"https://www.viewbug.com/member/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " on ViewBug", " | ViewBug")
    if not title or title.lower() in ("viewbug", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="viewbug_intel",
        title=f"ViewBug: {h}",
        url=url,
        snippet=f"ViewBug photography community: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "viewbug", "value": h,
              "url": url, "display_name": title},
    )])


async def smugmug_intel(client: Client, seed: str) -> ModuleResult:
    """SmugMug photography portfolio lookup."""
    h = _h(seed)
    url = f"https://{h}.smugmug.com/"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " | SmugMug", " - SmugMug")
    if not title or title.lower() in ("smugmug", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="smugmug_intel",
        title=f"SmugMug: {h}",
        url=url,
        snippet=f"SmugMug photo portfolio: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "smugmug", "value": h,
              "url": url, "display_name": title},
    )])


async def imgur_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Imgur image sharing community profile."""
    h = _h(seed)
    url = f"https://imgur.com/user/{h}"
    r = await client.get(url, headers=_UA)
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    title = _strip(_og(r.text), " - Imgur", " | Imgur")
    if not title or title.lower() in ("imgur", ""):
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="imgur_deep_intel",
        title=f"Imgur: {h}",
        url=url,
        snippet=f"Imgur community member: {title}",
        evidence="profile_page", tier=1,
        data={"class": "account", "platform": "imgur", "value": h,
              "url": url, "display_name": title},
    )])
