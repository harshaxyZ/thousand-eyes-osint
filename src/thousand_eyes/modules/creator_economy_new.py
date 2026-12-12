"""Creator economy platform arms — Behance, Dribbble, Fiverr, Upwork, Etsy, Redbubble,
Patreon, Ko-fi, BuyMeACoffee, Gumroad, Substack deep, Ghost blog.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_OG_TITLE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', re.I)
_OG_TITLE2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', re.I)


def _og(text: str) -> str:
    m = _OG_TITLE.search(text) or _OG_TITLE2.search(text)
    return m.group(1).strip() if m else ""


async def behance_deep(client: Client, seed: str) -> ModuleResult:
    """Behance creative portfolio — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="behance_deep: no handle")

    url = f"https://www.behance.net/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" on Behance", " | Behance", " - Behance"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="behance_deep",
            title=f"Behance: {handle}",
            url=url,
            snippet=f"Behance creative portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "behance_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def dribbble_deep(client: Client, seed: str) -> ModuleResult:
    """Dribbble design portfolio — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="dribbble_deep: no handle")

    url = f"https://dribbble.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" on Dribbble", " | Dribbble", " - Dribbble"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dribbble_deep",
            title=f"Dribbble: {handle}",
            url=url,
            snippet=f"Dribbble design portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "dribbble_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def fiverr_deep(client: Client, seed: str) -> ModuleResult:
    """Fiverr freelancer profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="fiverr_deep: no handle")

    url = f"https://www.fiverr.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Fiverr", " - Fiverr"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="fiverr_deep",
            title=f"Fiverr: {handle}",
            url=url,
            snippet=f"Fiverr freelancer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "fiverr_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def upwork_deep(client: Client, seed: str) -> ModuleResult:
    """Upwork freelancer profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="upwork_deep: no handle")

    url = f"https://www.upwork.com/freelancers/~{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Upwork", " - Upwork"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="upwork_deep",
            title=f"Upwork: {handle}",
            url=url,
            snippet=f"Upwork freelancer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "upwork_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def etsy_shop(client: Client, seed: str) -> ModuleResult:
    """Etsy shop profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="etsy_shop: no handle")

    url = f"https://www.etsy.com/shop/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Etsy", " - Etsy"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="etsy_shop",
            title=f"Etsy: {handle}",
            url=url,
            snippet=f"Etsy handmade shop: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "etsy_shop",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def redbubble(client: Client, seed: str) -> ModuleResult:
    """Redbubble artist shop — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="redbubble: no handle")

    url = f"https://www.redbubble.com/people/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Redbubble", " - Redbubble"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="redbubble",
            title=f"Redbubble: {handle}",
            url=url,
            snippet=f"Redbubble artist shop: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "redbubble",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def patreon_deep(client: Client, seed: str) -> ModuleResult:
    """Patreon creator profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="patreon_deep: no handle")

    url = f"https://www.patreon.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Patreon", " - Patreon", " creating"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="patreon_deep",
            title=f"Patreon: {handle}",
            url=url,
            snippet=f"Patreon creator page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "patreon_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def ko_fi(client: Client, seed: str) -> ModuleResult:
    """Ko-fi creator profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="ko_fi: no handle")

    url = f"https://ko-fi.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Ko-fi", " | Ko-fi"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ko_fi",
            title=f"Ko-fi: {handle}",
            url=url,
            snippet=f"Ko-fi creator donation page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ko_fi",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def buymeacoffee(client: Client, seed: str) -> ModuleResult:
    """Buy Me a Coffee creator profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="buymeacoffee: no handle")

    url = f"https://www.buymeacoffee.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Buy Me a Coffee", " - Buy Me a Coffee"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="buymeacoffee",
            title=f"Buy Me a Coffee: {handle}",
            url=url,
            snippet=f"Buy Me a Coffee support page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "buymeacoffee",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def gumroad(client: Client, seed: str) -> ModuleResult:
    """Gumroad creator storefront — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gumroad: no handle")

    url = f"https://gumroad.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Gumroad", " - Gumroad"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gumroad",
            title=f"Gumroad: {handle}",
            url=url,
            snippet=f"Gumroad digital product storefront: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gumroad",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def substack_deep(client: Client, seed: str) -> ModuleResult:
    """Substack newsletter — og:title check via subdomain."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="substack_deep: no handle")

    url = f"https://{handle}.substack.com"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            m = re.search(r"<title[^>]*>([^<]+)</title>", r.text, re.I)
            title = m.group(1).strip() if m else handle
        for suffix in [" | Substack", " - Substack"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title or title.lower() == "substack":
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="substack_deep",
            title=f"Substack: {handle}",
            url=url,
            snippet=f"Substack newsletter: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "substack_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def ghost_blog(client: Client, seed: str) -> ModuleResult:
    """Ghost blog site — og:title check via subdomain."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="ghost_blog: no handle")

    url = f"https://{handle}.ghost.io"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            m = re.search(r"<title[^>]*>([^<]+)</title>", r.text, re.I)
            title = m.group(1).strip() if m else handle
        if not title or title.lower() == "ghost":
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ghost_blog",
            title=f"Ghost blog: {handle}",
            url=url,
            snippet=f"Ghost publishing blog: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ghost_blog",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
