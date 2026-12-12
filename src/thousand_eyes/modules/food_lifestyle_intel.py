"""Food, cooking, and lifestyle platform arms.

Covers recipe sharing, food communities, meal tracking platforms.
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


async def allrecipes_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Allrecipes home cook profile."""
        h = _h(seed)
        url = f"https://www.allrecipes.com/cook/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Allrecipes", " - Allrecipes")
        if not title or title.lower() in ("allrecipes", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="allrecipes_intel",
            title=f"Allrecipes: {h}",
            url=url,
            snippet=f"Allrecipes home cook profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "allrecipes", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def food_com_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Food.com recipe contributor profile."""
        h = _h(seed)
        url = f"https://www.food.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Food.com", " | Food.com")
        if not title or title.lower() in ("food.com", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="food_com_intel",
            title=f"Food.com: {h}",
            url=url,
            snippet=f"Food.com recipe contributor: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "food_com", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def tastebook_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Cookpad recipe sharing community (global site)."""
        h = _h(seed)
        url = f"https://cookpad.com/en/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Cookpad", " | Cookpad")
        if not title or title.lower() in ("cookpad", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tastebook_intel",
            title=f"Cookpad: {h}",
            url=url,
            snippet=f"Cookpad recipe profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "cookpad", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def myfitnesspal_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """MyFitnessPal nutrition and fitness tracker profile."""
        h = _h(seed)
        url = f"https://www.myfitnesspal.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "'s Food Diary | MyFitnessPal", " | MyFitnessPal")
        if not title or title.lower() in ("myfitnesspal", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="myfitnesspal_intel",
            title=f"MyFitnessPal: {h}",
            url=url,
            snippet=f"MyFitnessPal fitness profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "myfitnesspal", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def cronometer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Cronometer nutrition tracking public profile."""
        h = _h(seed)
        url = f"https://cronometer.com/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Cronometer", " - Cronometer")
        if not title or title.lower() in ("cronometer", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="cronometer_intel",
            title=f"Cronometer: {h}",
            url=url,
            snippet=f"Cronometer nutrition profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "cronometer", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def vivino_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Vivino wine community profile."""
        h = _h(seed)
        url = f"https://www.vivino.com/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Vivino", " - Vivino")
        if not title or title.lower() in ("vivino", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vivino_intel",
            title=f"Vivino: {h}",
            url=url,
            snippet=f"Vivino wine community member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vivino", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def untappd_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Untappd beer check-in and review community."""
        h = _h(seed)
        url = f"https://untappd.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Untappd", " | Untappd")
        if not title or title.lower() in ("untappd", ""):
            return ModuleResult()
        # Try to get check-in count
        ci_m = re.search(r'(\d[\d,]+)\s+check-in', r.text, re.I)
        snippet = f"Untappd beer community: {title}"
        if ci_m:
            snippet += f" — {ci_m.group(1)} check-ins"
        return ModuleResult(findings=[Finding(
            kind="account", source="untappd_intel",
            title=f"Untappd: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "untappd", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

