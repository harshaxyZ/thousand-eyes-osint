"""Payment & creator monetisation intelligence — public tip/creator pages.

Covers: Patreon, Buy Me a Coffee, Ko-fi, GoFundMe, Streamlabs, Throne,
Boosty, SubscribeStar, Fanbox, Benevity.

All sources are public-facing creator/fundraiser profile pages.
No private data is accessed.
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
# 1. Patreon
# ---------------------------------------------------------------------------
async def patreon_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Patreon creator: https://www.patreon.com/{handle}"""
        h = _h(seed)
        url = f"https://www.patreon.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Patreon", " - Patreon", " creating ", " are creating ")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="patreon_intel",
            title=f"Patreon: {h}",
            url=url,
            snippet=f"Patreon creator page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "patreon", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 2. Buy Me a Coffee
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def buymeacoffee_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Buy Me a Coffee: https://www.buymeacoffee.com/{handle}"""
        h = _h(seed)
        url = f"https://www.buymeacoffee.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Buy Me a Coffee", " - Buy Me a Coffee")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="buymeacoffee_intel",
            title=f"Buy Me a Coffee: {h}",
            url=url,
            snippet=f"Buy Me a Coffee creator: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "buymeacoffee", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 3. Ko-fi
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def kofi_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Ko-fi creator: https://ko-fi.com/{handle}"""
        h = _h(seed)
        url = f"https://ko-fi.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Ko-fi", " - Ko-fi", "Support ", " on Ko-fi!")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kofi_intel",
            title=f"Ko-fi: {h}",
            url=url,
            snippet=f"Ko-fi creator page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kofi", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 4. GoFundMe
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def gofundme_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GoFundMe organizer: https://www.gofundme.com/f/{handle}"""
        h = _h(seed)
        url = f"https://www.gofundme.com/f/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | GoFundMe", " - GoFundMe")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gofundme_intel",
            title=f"GoFundMe: {h}",
            url=url,
            snippet=f"GoFundMe campaign: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gofundme", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 5. Streamlabs
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def streamlabs_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Streamlabs tip page: https://streamlabs.com/{handle}"""
        h = _h(seed)
        url = f"https://streamlabs.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Streamlabs", " - Streamlabs")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="streamlabs_intel",
            title=f"Streamlabs: {h}",
            url=url,
            snippet=f"Streamlabs tip page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "streamlabs", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 6. Throne (wishlist)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def throne_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Throne wishlist: https://throne.com/{handle}"""
        h = _h(seed)
        url = f"https://throne.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "'s Throne", " | Throne", " - Throne")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="throne_intel",
            title=f"Throne: {h}",
            url=url,
            snippet=f"Throne wishlist: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "throne", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 7. Boosty (Russian Patreon)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def boosty_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Boosty creator (Russian Patreon): https://boosty.to/{handle}"""
        h = _h(seed)
        url = f"https://boosty.to/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Boosty", " - Boosty")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="boosty_intel",
            title=f"Boosty: {h}",
            url=url,
            snippet=f"Boosty creator page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "boosty", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 8. SubscribeStar
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def subscribestar_intel(client: Client, seed: str) -> ModuleResult:
    """SubscribeStar creator: https://www.subscribestar.adult/{handle}"""
    h = _h(seed)
    findings: list[Finding] = []
    for url in [
        f"https://www.subscribestar.adult/{h}",
        f"https://www.subscribestar.com/{h}",
    ]:
        r = await client.get(url, headers=_UA)
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " | SubscribeStar", " - SubscribeStar")
            if title and h in title.lower():
                findings.append(Finding(
                    kind="account", source="subscribestar_intel",
                    title=f"SubscribeStar: {h}",
                    url=url,
                    snippet=f"SubscribeStar creator: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "subscribestar", "value": h, "url": url, "display_name": title},
                ))
                break
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 9. Fanbox (Japanese creator platform)
# ---------------------------------------------------------------------------

async def fanbox_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pixiv Fanbox creator: https://www.fanbox.cc/@{handle}"""
        h = _h(seed)
        url = f"https://www.fanbox.cc/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | FANBOX", " - FANBOX", " | fanbox.cc", " - fanbox.cc")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="fanbox_intel",
            title=f"Fanbox: {h}",
            url=url,
            snippet=f"Pixiv Fanbox creator: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "fanbox", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 10. Benevity (corporate giving platform)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def benevity_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Benevity charity search: https://benevity.com/charity-search?q={handle}"""
        h = _h(seed)
        url = f"https://www.benevity.com/charity-search?q={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Benevity is a SPA, check for handle name in raw page
        if h not in r.text.lower():
            return ModuleResult()
        title = _strip(_og(r.text), " | Benevity", " - Benevity")
        return ModuleResult(findings=[Finding(
            kind="account", source="benevity_intel",
            title=f"Benevity: {h}",
            url=url,
            snippet=f"Benevity corporate giving: {title or h}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "benevity", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

