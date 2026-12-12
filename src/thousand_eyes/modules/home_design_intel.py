"""Home, interior design, and hospitality platform intelligence.

Covers interior design communities, vacation rental hosts, and home improvement platforms.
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
# 1. Houzz
# ---------------------------------------------------------------------------
async def houzz_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.houzz.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Houzz", " - Houzz")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="houzz_intel",
            title=f"Houzz: {h}",
            url=url,
            snippet=f"Houzz profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "houzz", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 2. Apartment Therapy
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def apartment_therapy_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.apartmenttherapy.com/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Apartment Therapy", " - Apartment Therapy")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="apartment_therapy_intel",
            title=f"Apartment Therapy: {h}",
            url=url,
            snippet=f"Apartment Therapy profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "apartment_therapy", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 3. Room (interior design app)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def room_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://room.co/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Room", " - Room")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="room_intel",
            title=f"Room.co: {h}",
            url=url,
            snippet=f"Room interior design profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "room", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 4. HomeDesign community (Houzz community boards as fallback)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def home_design_intel_base(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.houzz.com/discussions/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Houzz", " - Houzz")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="home_design_intel_base",
            title=f"Houzz Community: {h}",
            url=url,
            snippet=f"Home design community profile: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "houzz_community", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 5. Pinterest home boards
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def pinterest_home_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.pinterest.com/{h}/home/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Pinterest", " on Pinterest")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="pinterest_home_intel",
            title=f"Pinterest (home boards): {h}",
            url=url,
            snippet=f"Pinterest home boards: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pinterest", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 6. RoomSketcher
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def roomsketcher_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.roomsketcher.com/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | RoomSketcher", " - RoomSketcher")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="roomsketcher_intel",
            title=f"RoomSketcher: {h}",
            url=url,
            snippet=f"RoomSketcher profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "roomsketcher", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 7. VRBO / HomeAway host
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def homeaway_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.vrbo.com/owner/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | VRBO", " - VRBO", " | HomeAway", " - HomeAway")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="homeaway_intel",
            title=f"VRBO Host: {h}",
            url=url,
            snippet=f"VRBO/HomeAway host profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vrbo", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 8. Airbnb host profile
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def airbnb_host_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.airbnb.com/users/show/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Airbnb", " | Airbnb")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="airbnb_host_intel",
            title=f"Airbnb Host: {h}",
            url=url,
            snippet=f"Airbnb host profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "airbnb", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 9. Couchsurfing deep
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def couchsurfing_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.couchsurfing.com/people/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Couchsurfing", " - Couchsurfing")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="couchsurfing_deep_intel",
            title=f"Couchsurfing: {h}",
            url=url,
            snippet=f"Couchsurfing profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "couchsurfing", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 10. HipCamp host
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def hipcamp_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.hipcamp.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | HipCamp", " - HipCamp")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="hipcamp_intel",
            title=f"HipCamp: {h}",
            url=url,
            snippet=f"HipCamp host profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hipcamp", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 11. HipFlat real estate
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def hipflat_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.hipflat.com/agent/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | HipFlat", " - HipFlat")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="hipflat_intel",
            title=f"HipFlat: {h}",
            url=url,
            snippet=f"HipFlat real estate profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hipflat", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 12. FixYa home repair
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def fixya_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.fixya.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | FixYa", " - FixYa")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="fixya_intel",
            title=f"FixYa: {h}",
            url=url,
            snippet=f"FixYa home repair profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "fixya", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 13. Instructables home projects
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def instructables_home_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.instructables.com/member/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Instructables", " | Instructables")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="instructables_home_intel",
            title=f"Instructables: {h}",
            url=url,
            snippet=f"Instructables maker profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "instructables", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 14. Better Homes & Gardens community
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def bhg_circle_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.bhg.com/member/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Better Homes & Gardens", " - BHG")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bhg_circle_intel",
            title=f"BHG Community: {h}",
            url=url,
            snippet=f"Better Homes & Gardens community profile: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bhg", "value": h,
                  "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 15. Dwell magazine community
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def dwell_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.dwell.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Dwell", " - Dwell")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dwell_intel",
            title=f"Dwell: {h}",
            url=url,
            snippet=f"Dwell magazine community profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "dwell", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

