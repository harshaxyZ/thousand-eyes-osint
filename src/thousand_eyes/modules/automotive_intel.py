"""Automotive, car, motorsport, and vehicle community arms."""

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


async def edmunds_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Edmunds car community member profile."""
        h = _h(seed)
        r = await client.get(f"https://www.edmunds.com/community/members/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Edmunds", " - Edmunds")
        if not og:
            return ModuleResult()
        url = f"https://www.edmunds.com/community/members/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="edmunds_intel",
            title=f"Edmunds: {og}",
            url=url, snippet=f"Edmunds car community: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "edmunds", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def cars_com_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Cars.com dealer/reviewer profile."""
        h = _h(seed)
        r = await client.get(f"https://www.cars.com/dealers/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Cars.com", " - Cars.com")
        if not og:
            return ModuleResult()
        url = f"https://www.cars.com/dealers/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="cars_com_intel",
            title=f"Cars.com: {og}",
            url=url, snippet=f"Cars.com: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "cars_com", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def autotrader_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AutoTrader dealer profile."""
        h = _h(seed)
        r = await client.get(f"https://www.autotrader.com/car-dealers/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | AutoTrader", " - AutoTrader")
        if not og:
            return ModuleResult()
        url = f"https://www.autotrader.com/car-dealers/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="autotrader_intel",
            title=f"AutoTrader: {og}",
            url=url, snippet=f"AutoTrader: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "autotrader", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def motorsport_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Motorsport.com author/contributor profile."""
        h = _h(seed)
        r = await client.get(f"https://www.motorsport.com/all/author/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Motorsport.com", " - Motorsport.com")
        if not og:
            return ModuleResult()
        url = f"https://www.motorsport.com/all/author/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="motorsport_intel",
            title=f"Motorsport.com: {og}",
            url=url, snippet=f"Motorsport.com author: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "motorsport", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def f1_fantasy_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """F1 Fantasy team profile."""
        h = _h(seed)
        r = await client.get(f"https://fantasy.formula1.com/en/game/minileague/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | F1 Fantasy", " - Formula 1")
        if not og:
            return ModuleResult()
        url = f"https://fantasy.formula1.com/en/game/minileague/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="f1_fantasy_intel",
            title=f"F1 Fantasy: {og}",
            url=url, snippet=f"F1 Fantasy: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "f1_fantasy", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def bimmerpost_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """BimmerPost BMW forum member (Discourse)."""
        h = _h(seed)
        r = await client.get(
            f"https://bimmerpost.com/forums/member.php?username={h}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | BimmerPost", " - BimmerPost")
        if not og:
            return ModuleResult()
        url = f"https://bimmerpost.com/forums/member.php?username={h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="bimmerpost_intel",
            title=f"BimmerPost: {og}",
            url=url, snippet=f"BimmerPost BMW forum: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bimmerpost", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def ford_forum_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Ford-trucks / Mustang7G forum community (Discourse JSON)."""
        h = _h(seed)
        r = await client.get(
            f"https://www.mustang7g.com/forums/u/{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        post_count = user.get("post_count") or 0
        url = f"https://www.mustang7g.com/forums/u/{username}"
        snippet = f"Mustang7G: {name or username}"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="ford_forum_intel",
            title=f"Mustang7G: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mustang7g", "value": h,
                  "url": url, "display_name": name or username, "post_count": post_count},
        )])
    except Exception:
        return ModuleResult()

async def miata_net_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Miata.net roadster forum member."""
        h = _h(seed)
        r = await client.get(
            f"https://forum.miata.net/vb/member.php?username={h}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Miata.net", " - Miata.net", " - MX-5 Miata")
        if not og:
            return ModuleResult()
        url = f"https://forum.miata.net/vb/member.php?username={h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="miata_net_intel",
            title=f"Miata.net: {og}",
            url=url, snippet=f"Miata.net forum: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "miata_net", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def caranddriver_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Car and Driver author profile."""
        h = _h(seed)
        r = await client.get(f"https://www.caranddriver.com/author/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Car and Driver", " - Car and Driver")
        if not og:
            return ModuleResult()
        url = f"https://www.caranddriver.com/author/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="caranddriver_intel",
            title=f"Car and Driver: {og}",
            url=url, snippet=f"Car and Driver author: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "caranddriver", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def topgear_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Top Gear contributor/author profile."""
        h = _h(seed)
        r = await client.get(f"https://www.topgear.com/authors/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Top Gear", " - Top Gear")
        if not og:
            return ModuleResult()
        url = f"https://www.topgear.com/authors/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="topgear_intel",
            title=f"Top Gear: {og}",
            url=url, snippet=f"Top Gear: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "topgear", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def jalopnik_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Jalopnik automotive news author."""
        h = _h(seed)
        r = await client.get(f"https://jalopnik.com/author/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Jalopnik", " - Jalopnik")
        if not og:
            return ModuleResult()
        url = f"https://jalopnik.com/author/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="jalopnik_intel",
            title=f"Jalopnik: {og}",
            url=url, snippet=f"Jalopnik: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "jalopnik", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def hemmings_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Hemmings classic car marketplace seller."""
        h = _h(seed)
        r = await client.get(f"https://www.hemmings.com/classifieds/dealer/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Hemmings", " - Hemmings Motor News")
        if not og:
            return ModuleResult()
        url = f"https://www.hemmings.com/classifieds/dealer/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="hemmings_intel",
            title=f"Hemmings: {og}",
            url=url, snippet=f"Hemmings classic car dealer: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hemmings", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def bring_a_trailer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bring a Trailer auction member profile."""
        h = _h(seed)
        r = await client.get(f"https://bringatrailer.com/member/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Bring a Trailer", " - BaT")
        if not og:
            return ModuleResult()
        url = f"https://bringatrailer.com/member/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="bring_a_trailer_intel",
            title=f"Bring a Trailer: {og}",
            url=url, snippet=f"Bring a Trailer: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bring_a_trailer", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def rennlist_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Rennlist Porsche enthusiast forum member."""
        h = _h(seed)
        r = await client.get(
            f"https://rennlist.com/forums/member.php?username={h}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Rennlist", " - Rennlist")
        if not og:
            return ModuleResult()
        url = f"https://rennlist.com/forums/member.php?username={h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="rennlist_intel",
            title=f"Rennlist: {og}",
            url=url, snippet=f"Rennlist Porsche forum: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "rennlist", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

