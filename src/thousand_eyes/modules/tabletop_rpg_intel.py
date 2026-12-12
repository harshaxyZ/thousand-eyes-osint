"""Tabletop RPG, board game, and miniature wargaming community intelligence — 15 arms.

Covers board game trackers (BoardGameGeek, RPGGeek), virtual tabletop platforms
(D&D Beyond, Roll20, Foundry VTT, Fantasy Grounds), RPG publishing (DMsGuild,
DriveThruRPG), Warhammer/miniature wargaming communities (Warhammer World,
Bolter & Chainsword, DakkaDakka, The Grand Alliance), and RPG/fantasy content
platforms (Reddit RPG, Critical Role, Nerdist D&D).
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
        html,
        re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. bgg_intel
# ---------------------------------------------------------------------------
async def bgg_intel(client: Client, seed: str) -> ModuleResult:
    """BoardGameGeek user profile."""
    h = _h(seed)
    url = f"https://www.boardgamegeek.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | BoardGameGeek")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bgg_intel",
            title=f"BoardGameGeek: {og}",
            url=url, snippet=f"BoardGameGeek user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "boardgamegeek", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. rpggeek_intel
# ---------------------------------------------------------------------------
async def rpggeek_intel(client: Client, seed: str) -> ModuleResult:
    """RPGGeek user profile."""
    h = _h(seed)
    url = f"https://www.rpggeek.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rpggeek_intel",
            title=f"RPGGeek: {og}",
            url=url, snippet=f"RPGGeek user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "rpggeek", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. dnd_beyond_intel
# ---------------------------------------------------------------------------
async def dnd_beyond_intel(client: Client, seed: str) -> ModuleResult:
    """D&D Beyond character list profile."""
    h = _h(seed)
    url = f"https://www.dndbeyond.com/profile/{h}/characters"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dnd_beyond_intel",
            title=f"D&D Beyond: {og}",
            url=url, snippet=f"D&D Beyond profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "dndbeyond", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. roll20_intel
# ---------------------------------------------------------------------------
async def roll20_intel(client: Client, seed: str) -> ModuleResult:
    """Roll20.net tabletop RPG platform user."""
    h = _h(seed)
    url = f"https://app.roll20.net/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="roll20_intel",
            title=f"Roll20: {og}",
            url=url, snippet=f"Roll20 tabletop user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "roll20", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. foundry_intel
# ---------------------------------------------------------------------------
async def foundry_intel(client: Client, seed: str) -> ModuleResult:
    """Foundry VTT community profile."""
    h = _h(seed)
    url = f"https://foundryvtt.com/community/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="foundry_intel",
            title=f"Foundry VTT: {og}",
            url=url, snippet=f"Foundry VTT community member: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "foundryvtt", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. fantasy_grounds_intel
# ---------------------------------------------------------------------------
async def fantasy_grounds_intel(client: Client, seed: str) -> ModuleResult:
    """Fantasy Grounds forum member profile."""
    h = _h(seed)
    url = f"https://www.fantasygrounds.com/forums/member.php?u={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="fantasy_grounds_intel",
            title=f"Fantasy Grounds: {og}",
            url=url, snippet=f"Fantasy Grounds forum member: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "fantasygrounds", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. dmsguild_intel
# ---------------------------------------------------------------------------
async def dmsguild_intel(client: Client, seed: str) -> ModuleResult:
    """DMsGuild RPG publisher profile."""
    h = _h(seed)
    url = f"https://www.dmsguild.com/browse.php?author={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dmsguild_intel",
            title=f"DMsGuild: {og}",
            url=url, snippet=f"DMsGuild RPG publisher: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "dmsguild", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. drivethrurpg_intel
# ---------------------------------------------------------------------------
async def drivethrurpg_intel(client: Client, seed: str) -> ModuleResult:
    """DriveThruRPG publisher profile."""
    h = _h(seed)
    url = f"https://www.drivethrurpg.com/browse.php?author={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="drivethrurpg_intel",
            title=f"DriveThruRPG: {og}",
            url=url, snippet=f"DriveThruRPG publisher: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "drivethrurpg", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. warhammerworld_intel
# ---------------------------------------------------------------------------
async def warhammerworld_intel(client: Client, seed: str) -> ModuleResult:
    """Warhammer Community author profile."""
    h = _h(seed)
    url = f"https://www.warhammer-community.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="warhammerworld_intel",
            title=f"Warhammer Community: {og}",
            url=url, snippet=f"Warhammer Community author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "warhammer_community", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. bolter_intel
# ---------------------------------------------------------------------------
async def bolter_intel(client: Client, seed: str) -> ModuleResult:
    """Bolter & Chainsword Warhammer 40k forum profile."""
    h = _h(seed)
    url = f"https://bolterandchainsword.com/profile/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bolter_intel",
            title=f"Bolter & Chainsword: {og}",
            url=url, snippet=f"Bolter & Chainsword WH40k forum member: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bolterandchainsword", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. dakkadakka_intel
# ---------------------------------------------------------------------------
async def dakkadakka_intel(client: Client, seed: str) -> ModuleResult:
    """DakkaDakka miniature wargaming community profile."""
    h = _h(seed)
    url = f"https://www.dakkadakka.com/dakkaforum/user/profile/{h}.page"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dakkadakka_intel",
            title=f"DakkaDakka: {og}",
            url=url, snippet=f"DakkaDakka miniature wargaming member: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "dakkadakka", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. tga_intel
# ---------------------------------------------------------------------------
async def tga_intel(client: Client, seed: str) -> ModuleResult:
    """The Grand Alliance (Age of Sigmar) community profile."""
    h = _h(seed)
    url = f"https://www.tga.community/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tga_intel",
            title=f"The Grand Alliance: {og}",
            url=url, snippet=f"The Grand Alliance AoS community member: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "tga_community", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. reddit_rpg_intel
# ---------------------------------------------------------------------------
async def reddit_rpg_intel(client: Client, seed: str) -> ModuleResult:
    """Reddit RPG community user profile."""
    h = _h(seed)
    url = f"https://www.reddit.com/user/{h}/?filter=comments"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="reddit_rpg_intel",
            title=f"Reddit RPG: {og}",
            url=url, snippet=f"Reddit user (RPG context): {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "reddit_rpg", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. critical_role_intel
# ---------------------------------------------------------------------------
async def critical_role_intel(client: Client, seed: str) -> ModuleResult:
    """Critical Role community author profile."""
    h = _h(seed)
    url = f"https://critrole.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="critical_role_intel",
            title=f"Critical Role: {og}",
            url=url, snippet=f"Critical Role community author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "critrole", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. nerdist_intel
# ---------------------------------------------------------------------------
async def nerdist_intel(client: Client, seed: str) -> ModuleResult:
    """Nerdist D&D/tabletop RPG author profile."""
    h = _h(seed)
    url = f"https://nerdist.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="nerdist_intel",
            title=f"Nerdist: {og}",
            url=url, snippet=f"Nerdist D&D/tabletop author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "nerdist", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()
