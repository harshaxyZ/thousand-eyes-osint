"""travel_adventure_intel.py — 15 arms for travel booking, adventure tourism,
and travel community platforms."""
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
# 1. IATA
# ---------------------------------------------------------------------------
async def iata_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """IATA travel agent member search."""
        h = _h(seed)
        r = await client.get(
            f"https://www.iata.org/en/pages/member-search/?query={h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://www.iata.org/en/pages/member-search/?query={h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="iata_intel",
            title=f"IATA: {og}",
            url=url, snippet=f"IATA member search: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "iata", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 2. Couchsurfing
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def couchsurfing_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Couchsurfing traveler profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.couchsurfing.com/people/{h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Couchsurfing")
        if not og:
            return ModuleResult()
        url = f"https://www.couchsurfing.com/people/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="couchsurfing_intel",
            title=f"Couchsurfing: {og}",
            url=url, snippet=f"Couchsurfing traveler: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "couchsurfing", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 3. WarmShowers
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def warmshowers_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """WarmShowers cycling host profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.warmshowers.org/user/{h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://www.warmshowers.org/user/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="warmshowers_intel",
            title=f"WarmShowers: {og}",
            url=url, snippet=f"WarmShowers cycling host: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "warmshowers", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 4. Travelfish
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def travelfish_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Travelfish Asia travel author profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.travelfish.org/about/{h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://www.travelfish.org/about/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="travelfish_intel",
            title=f"Travelfish: {og}",
            url=url, snippet=f"Travelfish Asia author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "travelfish", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 5. Lonely Planet
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def lonely_planet_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Lonely Planet author profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.lonelyplanet.com/authors/{h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Lonely Planet")
        if not og:
            return ModuleResult()
        url = f"https://www.lonelyplanet.com/authors/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="lonely_planet_intel",
            title=f"Lonely Planet: {og}",
            url=url, snippet=f"Lonely Planet author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "lonely_planet", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 6. Rough Guides
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def roughguides_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Rough Guides travel author profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.roughguides.com/authors/{h}/",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://www.roughguides.com/authors/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="roughguides_intel",
            title=f"Rough Guides: {og}",
            url=url, snippet=f"Rough Guides author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "roughguides", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 7. Matador Network
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def matador_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """MatadorNetwork travel writer profile."""
        h = _h(seed)
        r = await client.get(
            f"https://matadornetwork.com/author/{h}/",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Matador Network")
        if not og:
            return ModuleResult()
        url = f"https://matadornetwork.com/author/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="matador_intel",
            title=f"Matador Network: {og}",
            url=url, snippet=f"MatadorNetwork travel writer: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "matador_network", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 8. Travel Blog
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def travel_blog_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Travel Blog community member profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.travelblog.org/Members/{h}.html",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://www.travelblog.org/Members/{h}.html"
        return ModuleResult(findings=[Finding(
            kind="account", source="travel_blog_intel",
            title=f"Travel Blog: {og}",
            url=url, snippet=f"Travel Blog member: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "travelblog", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 9. GlobalGrind travel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def globalgrind_travel_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GlobalGrind travel author profile."""
        h = _h(seed)
        r = await client.get(
            f"https://globalgrind.com/author/{h}/",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://globalgrind.com/author/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="globalgrind_travel_intel",
            title=f"GlobalGrind: {og}",
            url=url, snippet=f"GlobalGrind travel author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "globalgrind", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 10. Thorn Tree (Lonely Planet forum)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def thorn_tree_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Thorn Tree Lonely Planet forum user profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.lonelyplanet.com/thorntree/users/{h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://www.lonelyplanet.com/thorntree/users/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="thorn_tree_intel",
            title=f"Thorn Tree: {og}",
            url=url, snippet=f"Lonely Planet Thorn Tree forum: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "thorn_tree", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 11. World Nomads
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def world_nomads_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """World Nomads traveler author profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.worldnomads.com/explore/authors/{h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://www.worldnomads.com/explore/authors/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="world_nomads_intel",
            title=f"World Nomads: {og}",
            url=url, snippet=f"World Nomads traveler: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "world_nomads", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 12. Kayak
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def kayak_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Kayak travel search user profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.kayak.com/profile/{h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://www.kayak.com/profile/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="kayak_intel",
            title=f"Kayak: {og}",
            url=url, snippet=f"Kayak travel profile: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kayak", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 13. Hostelworld
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def hostelworld_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Hostelworld traveler account."""
        h = _h(seed)
        r = await client.get(
            f"https://www.hostelworld.com/account/{h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://www.hostelworld.com/account/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="hostelworld_intel",
            title=f"Hostelworld: {og}",
            url=url, snippet=f"Hostelworld traveler: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hostelworld", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 14. Booking.com
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def booking_com_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Booking.com reviewer profile."""
        h = _h(seed)
        r = await client.get(
            f"https://www.booking.com/reviewers.html?user={h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        url = f"https://www.booking.com/reviewers.html?user={h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="booking_com_intel",
            title=f"Booking.com: {og}",
            url=url, snippet=f"Booking.com reviewer: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "booking_com", "value": h,
                  "url": url, "display_name": og},
        )])


    # ---------------------------------------------------------------------------
    # 15. Wikivoyage
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def wikivoyage_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Wikivoyage travel contributor user page."""
        h = _h(seed)
        r = await client.get(
            f"https://en.wikivoyage.org/wiki/User:{h}",
            headers=_UA,
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Wikivoyage")
        if not og:
            return ModuleResult()
        url = f"https://en.wikivoyage.org/wiki/User:{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="wikivoyage_intel",
            title=f"Wikivoyage: {og}",
            url=url, snippet=f"Wikivoyage travel contributor: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wikivoyage", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

