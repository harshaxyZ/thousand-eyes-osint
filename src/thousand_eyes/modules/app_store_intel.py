"""App store and mobile developer platform arms.

Checks developer profiles on major app stores and mobile development platforms.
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


async def google_play_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Play Store developer profile."""
        h = _h(seed)
        # Google Play developer IDs are case-sensitive but try lowercased
        url = f"https://play.google.com/store/apps/developer?id={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for developer name in page
        dev_m = re.search(r'"developerName"\s*:\s*"([^"]+)"', r.text)
        if not dev_m:
            # Try og:title fallback
            title = _strip(_og(r.text), " - Google Play")
            if not title or title.lower() in ("google play", ""):
                return ModuleResult()
            dev_m_name = title
        else:
            dev_m_name = dev_m.group(1)
        app_count_m = re.search(r'(\d+)\s+(?:apps?|applications?)', r.text, re.I)
        snippet = f"Google Play developer: {dev_m_name}"
        if app_count_m:
            snippet += f" — {app_count_m.group(1)} apps"
        return ModuleResult(findings=[Finding(
            kind="account", source="google_play_intel",
            title=f"Google Play: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "google_play", "value": h,
                  "url": url, "display_name": dev_m_name},
        )])
    except Exception:
        return ModuleResult()

async def apple_developer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Apple App Store developer profile search."""
        h = _h(seed)
        # iTunes/App Store developer search API
        r = await client.get(
            f"https://itunes.apple.com/search?term={h}&entity=software&attribute=developerTerm&limit=3",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        results = d.get("results", [])
        if not results:
            return ModuleResult()
        # Find developer name match
        best = None
        for item in results[:3]:
            dev = str(item.get("artistName") or item.get("sellerName") or "").lower()
            if h.lower() in dev or dev.replace(" ", "") == h.lower():
                best = item
                break
        if not best:
            best = results[0]
        dev_name = best.get("artistName") or best.get("sellerName") or h
        dev_id = best.get("artistId") or ""
        url = f"https://apps.apple.com/developer/{dev_id}" if dev_id else f"https://apps.apple.com/search?term={h}"
        snippet = f"Apple App Store developer: {dev_name}"
        return ModuleResult(findings=[Finding(
            kind="account", source="apple_developer_intel",
            title=f"Apple App Store: {dev_name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "apple_appstore", "value": str(dev_id or h),
                  "url": url, "display_name": dev_name,
                  "real_name": dev_name if " " in dev_name else ""},
        )])
    except Exception:
        return ModuleResult()

async def f_droid_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """F-Droid open source Android app author profile."""
        h = _h(seed)
        url = f"https://f-droid.org/packages/?page=1&search={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for author name in results
        if "No packages found" in r.text or "0 packages" in r.text.lower():
            return ModuleResult()
        count_m = re.search(r'(\d+)\s+packages?', r.text, re.I)
        if not count_m:
            return ModuleResult()
        snippet = f"F-Droid open source author: {h} — {count_m.group(1)} packages"
        return ModuleResult(findings=[Finding(
            kind="account", source="f_droid_intel",
            title=f"F-Droid: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "fdroid", "value": h,
                  "url": url, "display_name": h},
        )])
    except Exception:
        return ModuleResult()

async def chrome_webstore_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Chrome Web Store extension developer profile."""
        h = _h(seed)
        url = f"https://chromewebstore.google.com/search/{h}?_category=extensions"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Try to find dev name
        dev_m = re.search(r'"author"\s*:\s*\{"name"\s*:\s*"([^"]+)"', r.text)
        if not dev_m:
            return ModuleResult()
        dev_name = dev_m.group(1)
        if h.lower() not in dev_name.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="chrome_webstore_intel",
            title=f"Chrome Web Store: {dev_name}",
            url=url,
            snippet=f"Chrome extension developer: {dev_name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "chrome_webstore", "value": h,
                  "url": url, "display_name": dev_name},
        )])
    except Exception:
        return ModuleResult()

async def firefox_addons_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Firefox Add-ons (AMO) developer profile (REST API)."""
        h = _h(seed)
        r = await client.get(
            f"https://addons.mozilla.org/api/v5/accounts/account/{h}/",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("username"):
            return ModuleResult()
        name = d.get("display_name") or d.get("username") or h
        username = d.get("username") or h
        num_addons = d.get("num_addons_listed", 0)
        url = f"https://addons.mozilla.org/en-US/firefox/user/{username}/"
        snippet = f"Firefox Add-ons developer: {name}"
        if num_addons:
            snippet += f" — {num_addons} add-ons listed"
        return ModuleResult(findings=[Finding(
            kind="account", source="firefox_addons_intel",
            title=f"Firefox Add-ons: {username}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "firefox_addons", "value": username,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def npm_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """npm package registry author deep profile."""
        h = _h(seed)
        r = await client.get(
            f"https://registry.npmjs.org/-/v1/search?text=author:{h}&size=5",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        pkgs = d.get("objects", [])
        if not pkgs:
            return ModuleResult()
        total = d.get("total", len(pkgs))
        url = f"https://www.npmjs.com/~{h}"
        # Try to get profile
        r2 = await client.get(url, headers=_UA)
        name = h
        if r2.status_code == 200:
            title = _strip(_og(r2.text), " | npm", " - npm")
            if title and title.lower() not in ("npm", ""):
                name = title
        snippet = f"npm packages by {name}: {total} packages published"
        return ModuleResult(findings=[Finding(
            kind="account", source="npm_deep_intel",
            title=f"npm: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "npm", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def pypi_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PyPI Python Package Index author profile."""
        h = _h(seed)
        r = await client.get(
            f"https://pypi.org/pypi/{h}/json",
            headers={"Accept": "application/json"}
        )
        if r.status_code == 200:
            # This is a package, not a user -- check author name
            d = r.json() or {}
            info = d.get("info") or {}
            author = info.get("author") or info.get("author_email") or ""
            if author:
                url = f"https://pypi.org/user/{h}/"
                return ModuleResult(findings=[Finding(
                    kind="account", source="pypi_intel",
                    title=f"PyPI package: {h}",
                    url=url,
                    snippet=f"PyPI Python package by {author}: {h}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "pypi", "value": h,
                          "url": url, "display_name": author},
                )])
        # Try user page
        url = f"https://pypi.org/user/{h}/"
        r2 = await client.get(url, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        title = _strip(_og(r2.text), " | PyPI", " - PyPI")
        if not title or title.lower() in ("pypi", ""):
            return ModuleResult()
        # Count packages
        count_m = re.search(r'(\d+)\s+projects?', r2.text, re.I)
        snippet = f"PyPI Python developer: {title}"
        if count_m:
            snippet += f" — {count_m.group(1)} packages"
        return ModuleResult(findings=[Finding(
            kind="account", source="pypi_intel",
            title=f"PyPI: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pypi", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

