"""Art and creative platform arm — Artfol, Cara.app, Newgrounds, Inkblot.art,
Redbubble, Society6, Zazzle, Spreadshirt.

Artists and creators often use these platforms under their real names or consistent
pseudonyms, and many expose bios, locations and linked social accounts.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.I)
    return m.group(1).strip() if m else ""


async def artfol_profile(client: Client, seed: str) -> ModuleResult:
    """Artfol: artist portfolio platform — og:title exposes artist name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="artfol_profile: no handle")

    url = f"https://artfol.co/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Artfol", " - Artfol", " (@" + handle + ")"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("artfol", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="artfol_profile",
            title=f"Artfol: {handle}",
            url=url,
            snippet=f"Artfol artist portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "artfol_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def cara_app(client: Client, seed: str) -> ModuleResult:
    """Cara.app: anti-AI artist platform — og:title exposes artist name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="cara_app: no handle")

    url = f"https://cara.app/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Cara", " - Cara", " on Cara"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("cara", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="cara_app",
            title=f"Cara.app: {handle}",
            url=url,
            snippet=f"Cara anti-AI artist platform profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "cara_app",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def newgrounds_user(client: Client, seed: str) -> ModuleResult:
    """Newgrounds: animation/art/game platform — og:title or subdomain check."""
    handle = seed.strip().lstrip("@").lower()
    if not handle:
        return ModuleResult(skipped="newgrounds_user: no handle")

    # Try user subdomain first
    url = f"https://{handle}.newgrounds.com"
    try:
        r = await client.get(url)
        if r.status_code == 200:
            title = _og(r.text)
            for suf in [" - Newgrounds.com", " | Newgrounds"]:
                if suf.lower() in title.lower():
                    title = title[:title.lower().rfind(suf.lower())].strip()
            if title and title.lower() not in ("newgrounds", ""):
                return ModuleResult(findings=[Finding(
                    kind="account", source="newgrounds_user",
                    title=f"Newgrounds: {handle}",
                    url=url,
                    snippet=f"Newgrounds creator profile: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "newgrounds_user",
                          "value": handle, "url": url, "display_name": title},
                )])
    except Exception:
        pass

    # Fallback to portal page
    portal_url = f"https://www.newgrounds.com/portal/contain/{handle}"
    try:
        r2 = await client.get(portal_url)
        if r2.status_code == 200:
            title2 = _og(r2.text)
            for suf in [" - Newgrounds.com", " | Newgrounds"]:
                if suf.lower() in title2.lower():
                    title2 = title2[:title2.lower().rfind(suf.lower())].strip()
            if title2 and title2.lower() not in ("newgrounds", ""):
                return ModuleResult(findings=[Finding(
                    kind="account", source="newgrounds_user",
                    title=f"Newgrounds: {handle}",
                    url=portal_url,
                    snippet=f"Newgrounds creator profile: {title2}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "newgrounds_user",
                          "value": handle, "url": portal_url, "display_name": title2},
                )])
    except Exception:
        pass

    return ModuleResult()


async def inkblot_art(client: Client, seed: str) -> ModuleResult:
    """Inkblot.art: art sharing platform — og:title exposes artist name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="inkblot_art: no handle")

    url = f"https://inkblot.art/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Inkblot", " - Inkblot"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("inkblot", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="inkblot_art",
            title=f"Inkblot.art: {handle}",
            url=url,
            snippet=f"Inkblot.art artist profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "inkblot_art",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def redbubble_deep(client: Client, seed: str) -> ModuleResult:
    """Redbubble: print-on-demand art — og:title exposes artist/shop name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="redbubble_deep: no handle")

    url = f"https://www.redbubble.com/people/{handle}/explore"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        # Format: "Name's Artist Shop | Redbubble"
        for suf in [" | Redbubble", " - Redbubble"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        # Strip "'s Artist Shop" or "'s artist shop"
        title = re.sub(r"'s Artist Shop$", "", title, flags=re.I).strip()
        if not title or title.lower() in ("redbubble", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="redbubble_deep",
            title=f"Redbubble: {handle}",
            url=url,
            snippet=f"Redbubble art shop: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "redbubble_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def society6_shop(client: Client, seed: str) -> ModuleResult:
    """Society6: artist marketplace — og:title exposes artist/shop name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="society6_shop: no handle")

    url = f"https://society6.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Society6", " - Society6"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("society6", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="society6_shop",
            title=f"Society6: {handle}",
            url=url,
            snippet=f"Society6 artist shop: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "society6_shop",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def zazzle_shop(client: Client, seed: str) -> ModuleResult:
    """Zazzle: custom product marketplace — og:title exposes designer name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="zazzle_shop: no handle")

    url = f"https://www.zazzle.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Zazzle", " - Zazzle"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("zazzle", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zazzle_shop",
            title=f"Zazzle: {handle}",
            url=url,
            snippet=f"Zazzle designer shop: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zazzle_shop",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def spreadshirt(client: Client, seed: str) -> ModuleResult:
    """Spreadshirt: custom apparel store — og:title exposes shop/designer name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="spreadshirt: no handle")

    url = f"https://www.spreadshirt.com/stores/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Spreadshirt", " - Spreadshirt"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("spreadshirt", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="spreadshirt",
            title=f"Spreadshirt: {handle}",
            url=url,
            snippet=f"Spreadshirt custom apparel store: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "spreadshirt",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
