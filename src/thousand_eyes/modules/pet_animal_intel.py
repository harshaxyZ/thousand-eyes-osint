"""Pet, animal, and companion-animal community platform intelligence.

Covers platforms for pet owners, rescue organizations, dog walkers, pet sitters,
and animal lovers: PetFinder, Adopt-a-Pet, RescueTime (productivity), Dogster,
Catster, Rover, Wag!, BringFido, Pawshake, Petco community, PetSmart community,
iHeartDogs, The Dodo, BoredPanda, and Chewy.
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


async def petfinder_intel(client: Client, seed: str) -> ModuleResult:
    """PetFinder shelter/rescue member profile: og:title."""
    h = _h(seed)
    url = f"https://www.petfinder.com/member/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Petfinder")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="petfinder_intel",
            title=f"PetFinder: {title}",
            url=url, snippet=f"PetFinder shelter/member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "petfinder", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def adoptapet_intel(client: Client, seed: str) -> ModuleResult:
    """Adopt-a-Pet rescue organization profile."""
    h = _h(seed)
    url = f"https://www.adoptapet.com/adoption_rescue/{h}.html"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Adopt-a-Pet")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="adoptapet_intel",
            title=f"Adopt-a-Pet: {title}",
            url=url, snippet=f"Adopt-a-Pet rescue: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "adoptapet", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def rescue_time_intel(client: Client, seed: str) -> ModuleResult:
    """RescueTime productivity tracker public profile."""
    h = _h(seed)
    url = f"https://www.rescuetime.com/people/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | RescueTime")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rescue_time_intel",
            title=f"RescueTime: {title}",
            url=url, snippet=f"RescueTime public profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rescuetime", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def dogster_intel(client: Client, seed: str) -> ModuleResult:
    """Dogster pet blog author profile."""
    h = _h(seed)
    url = f"https://www.dogster.com/the-scoop/authors/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Dogster")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dogster_intel",
            title=f"Dogster: {title}",
            url=url, snippet=f"Dogster pet blog author: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "dogster", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def catster_intel(client: Client, seed: str) -> ModuleResult:
    """Catster community author profile."""
    h = _h(seed)
    url = f"https://www.catster.com/the-scoop/authors/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Catster")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="catster_intel",
            title=f"Catster: {title}",
            url=url, snippet=f"Catster community author: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "catster", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def rover_intel(client: Client, seed: str) -> ModuleResult:
    """Rover pet sitter profile: og:title + review count."""
    h = _h(seed)
    url = f"https://www.rover.com/sitters/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Rover.com", " | Rover")
        if not title:
            return ModuleResult()
        snippet = f"Rover pet sitter: {title}"
        rev_m = re.search(r'([\d,]+)\s+Reviews?', r.text, re.I)
        if rev_m:
            snippet += f" — {rev_m.group(1)} reviews"
        return ModuleResult(findings=[Finding(
            kind="account", source="rover_intel",
            title=f"Rover: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rover", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def wagwalking_intel(client: Client, seed: str) -> ModuleResult:
    """Wag! dog walker / pet sitter profile."""
    h = _h(seed)
    url = f"https://wagwalking.com/sitter/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Wag!", " - Wag!")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="wagwalking_intel",
            title=f"Wag!: {title}",
            url=url, snippet=f"Wag! dog walker profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wagwalking", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def bringfido_intel(client: Client, seed: str) -> ModuleResult:
    """BringFido pet-travel member profile."""
    h = _h(seed)
    url = f"https://www.bringfido.com/members/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | BringFido")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bringfido_intel",
            title=f"BringFido: {title}",
            url=url, snippet=f"BringFido member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bringfido", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def pawshake_intel(client: Client, seed: str) -> ModuleResult:
    """Pawshake pet sitter profile."""
    h = _h(seed)
    url = f"https://www.pawshake.com/petsitter/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Pawshake")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="pawshake_intel",
            title=f"Pawshake: {title}",
            url=url, snippet=f"Pawshake pet sitter: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pawshake", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def petco_intel(client: Client, seed: str) -> ModuleResult:
    """Petco community forum user profile."""
    h = _h(seed)
    url = f"https://community.petco.com/t5/user/viewprofilepage/user-id/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Petco Community")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="petco_intel",
            title=f"Petco Community: {title}",
            url=url, snippet=f"Petco community member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "petco", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def petsmart_intel(client: Client, seed: str) -> ModuleResult:
    """PetSmart community forum user profile."""
    h = _h(seed)
    url = f"https://community.petsmart.com/t5/user/viewprofilepage/user-id/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | PetSmart Community")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="petsmart_intel",
            title=f"PetSmart Community: {title}",
            url=url, snippet=f"PetSmart community member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "petsmart", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def iheartdogs_intel(client: Client, seed: str) -> ModuleResult:
    """iHeartDogs author profile."""
    h = _h(seed)
    url = f"https://iheartdogs.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - iHeartDogs.com")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="iheartdogs_intel",
            title=f"iHeartDogs: {title}",
            url=url, snippet=f"iHeartDogs author: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "iheartdogs", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def thedodo_intel(client: Client, seed: str) -> ModuleResult:
    """The Dodo author profile."""
    h = _h(seed)
    url = f"https://www.thedodo.com/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | The Dodo")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="thedodo_intel",
            title=f"The Dodo: {title}",
            url=url, snippet=f"The Dodo author: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "thedodo", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def bored_panda_pets_intel(client: Client, seed: str) -> ModuleResult:
    """BoredPanda community author profile."""
    h = _h(seed)
    url = f"https://www.boredpanda.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Bored Panda")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bored_panda_pets_intel",
            title=f"BoredPanda: {title}",
            url=url, snippet=f"BoredPanda author: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "boredpanda", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def chewy_intel(client: Client, seed: str) -> ModuleResult:
    """Chewy pet store community / pharmacy profile page."""
    h = _h(seed)
    url = f"https://www.chewy.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Chewy")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="chewy_intel",
            title=f"Chewy: {title}",
            url=url, snippet=f"Chewy profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "chewy", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()
