"""URL shortener and redirect intelligence arms.

Checks custom shortlink pages, URL analytics dashboards, and
short domain profiles that reveal the creator's identity.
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


async def bitly_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bit.ly custom shortlink profile."""
        h = _h(seed)
        url = f"https://bitly.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Bitly", " - Bitly")
        if not title or title.lower() == "bitly":
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bitly_intel",
            title=f"Bitly: {h}",
            url=url,
            snippet=f"Bitly link profile: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bitly", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def rebrandly_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Rebrandly branded short domain profile."""
        h = _h(seed)
        url = f"https://rebrand.ly/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Rebrandly", " - Rebrandly")
        if not title or "rebrandly" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rebrandly_intel",
            title=f"Rebrandly: {h}",
            url=url,
            snippet=f"Rebrandly branded link: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "rebrandly", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def shortio_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Short.io custom link profile."""
        h = _h(seed)
        url = f"https://short.io/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Short.io", " - Short.io")
        if not title or "short.io" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="shortio_intel",
            title=f"Short.io: {h}",
            url=url,
            snippet=f"Short.io link profile: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "shortio", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def cutt_ly_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Cutt.ly stats page public profile."""
        h = _h(seed)
        url = f"https://cutt.ly/stats/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Cutt.ly", " - Cutt.ly")
        if not title or "cutt.ly" in title.lower() or "not found" in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="cutt_ly_intel",
            title=f"Cutt.ly: {h}",
            url=url,
            snippet=f"Cutt.ly link stats: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "cutt_ly", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def tinyurl_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TinyURL custom alias creator."""
        h = _h(seed)
        url = f"https://tinyurl.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # TinyURL redirects — if we get a 200 without redirect it's the main page
        if "tinyurl" in (r.url or url).lower() and "errorhelp" not in (r.url or url):
            return ModuleResult()
        dest_url = r.url or url
        title = _strip(_og(r.text), " | TinyURL")
        snippet = f"TinyURL alias /{h}"
        if title:
            snippet += f" → {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="tinyurl_intel",
            title=f"TinyURL: /{h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "tinyurl", "value": h,
                  "url": url},
        )])
    except Exception:
        return ModuleResult()

