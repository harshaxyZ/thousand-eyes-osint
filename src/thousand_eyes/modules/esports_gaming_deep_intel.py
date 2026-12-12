"""Esports, competitive gaming, and streaming community arms."""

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


async def vlr_gg_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """VLR.gg Valorant esports stats."""
        h = _h(seed)
        r = await client.get(f"https://www.vlr.gg/player/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - VLR.gg", " | VLR.gg")
        if not og:
            return ModuleResult()
        url = f"https://www.vlr.gg/player/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="vlr_gg_intel",
            title=f"VLR.gg: {og}",
            url=url, snippet=f"VLR.gg Valorant stats: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vlr_gg", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def aoe_nexus_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AoE Nexus Age of Empires player profile."""
        h = _h(seed)
        r = await client.get(f"https://aoenexus.com/player/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - AoE Nexus", " | AoE Nexus")
        if not og:
            return ModuleResult()
        url = f"https://aoenexus.com/player/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="aoe_nexus_intel",
            title=f"AoE Nexus: {og}",
            url=url, snippet=f"Age of Empires player: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "aoe_nexus", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def leagueofgraphs_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """League of Graphs LoL stats."""
        h = _h(seed)
        r = await client.get(
            f"https://www.leagueofgraphs.com/summoner/euw/{h}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - League of Graphs", " | League of Graphs")
        if not og:
            return ModuleResult()
        url = f"https://www.leagueofgraphs.com/summoner/euw/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="leagueofgraphs_intel",
            title=f"League of Graphs: {og}",
            url=url, snippet=f"League of Graphs LoL: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "leagueofgraphs", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def dotabuff_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Dotabuff Dota 2 player stats."""
        h = _h(seed)
        r = await client.get(f"https://www.dotabuff.com/players/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - DOTABUFF - Dota 2 Stats", " | DOTABUFF")
        if not og:
            return ModuleResult()
        url = f"https://www.dotabuff.com/players/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="dotabuff_intel",
            title=f"Dotabuff: {og}",
            url=url, snippet=f"Dota 2 stats: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "dotabuff", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def stratz_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """STRATZ Dota 2 analytics (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.stratz.com/api/v1/Player/{h}",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = (d.get("steamAccount") or {}).get("name") or h
        avatar = (d.get("steamAccount") or {}).get("avatar") or ""
        url = f"https://stratz.com/players/{h}"
        snippet = f"STRATZ: {name}"
        return ModuleResult(findings=[Finding(
            kind="account", source="stratz_intel",
            title=f"STRATZ: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "stratz", "value": h,
                  "url": url, "display_name": name, "avatar": avatar},
        )])
    except Exception:
        return ModuleResult()

async def aligulac_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Aligulac StarCraft 2 player (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://aligulac.com/api/v1/player/{h}/?format=json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("tag") or d.get("name") or h
        country = d.get("country") or ""
        team = d.get("current_team") or ""
        url = f"https://aligulac.com/players/{h}/"
        snippet = f"Aligulac SC2: {name}"
        if team:
            snippet += f" / {team}"
        return ModuleResult(findings=[Finding(
            kind="account", source="aligulac_intel",
            title=f"Aligulac SC2: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "aligulac", "value": h,
                  "url": url, "display_name": name, "country": country, "team": team},
        )])
    except Exception:
        return ModuleResult()

async def trackmania_exchange_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Trackmania Exchange map creator profile."""
        h = _h(seed)
        r = await client.get(
            f"https://trackmania.exchange/user/profile/{h}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | TrackMania Exchange", " - TMX")
        if not og:
            return ModuleResult()
        url = f"https://trackmania.exchange/user/profile/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="trackmania_exchange_intel",
            title=f"TrackMania Exchange: {og}",
            url=url, snippet=f"TMX: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "trackmania_exchange", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def rocket_league_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Rocket League Tracker player stats."""
        h = _h(seed)
        r = await client.get(
            f"https://rocketleague.tracker.network/rocket-league/profile/epic/{h}/overview",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Rocket League Tracker", " - Rocket League Tracker")
        if not og:
            return ModuleResult()
        url = f"https://rocketleague.tracker.network/rocket-league/profile/epic/{h}/overview"
        return ModuleResult(findings=[Finding(
            kind="account", source="rocket_league_intel",
            title=f"Rocket League: {og}",
            url=url, snippet=f"Rocket League: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rocket_league", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def apex_tracker_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Apex Legends Tracker player."""
        h = _h(seed)
        r = await client.get(
            f"https://apex.tracker.gg/apex/profile/origin/{h}/overview",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Apex Legends Tracker", " - Tracker")
        if not og:
            return ModuleResult()
        url = f"https://apex.tracker.gg/apex/profile/origin/{h}/overview"
        return ModuleResult(findings=[Finding(
            kind="account", source="apex_tracker_intel",
            title=f"Apex Legends: {og}",
            url=url, snippet=f"Apex Legends player: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "apex_tracker", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def overwatch_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Overwatch gg player stats."""
        h = _h(seed)
        r = await client.get(
            f"https://www.overbuff.com/players/{h}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Overbuff", " | Overbuff")
        if not og:
            return ModuleResult()
        url = f"https://www.overbuff.com/players/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="overwatch_intel",
            title=f"Overbuff: {og}",
            url=url, snippet=f"Overwatch stats: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "overbuff", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def warzone_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Warzone/COD Tracker player stats."""
        h = _h(seed)
        r = await client.get(
            f"https://cod.tracker.gg/warzone/profile/atvi/{h}/overview",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Warzone Tracker", " - COD Tracker")
        if not og:
            return ModuleResult()
        url = f"https://cod.tracker.gg/warzone/profile/atvi/{h}/overview"
        return ModuleResult(findings=[Finding(
            kind="account", source="warzone_intel",
            title=f"Warzone: {og}",
            url=url, snippet=f"Call of Duty Warzone: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "warzone", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def escape_from_tarkov_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Escape from Tarkov player stats."""
        h = _h(seed)
        r = await client.get(
            f"https://tarkov.dev/player/{h}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Tarkov.dev", " | Tarkov.dev")
        if not og:
            return ModuleResult()
        url = f"https://tarkov.dev/player/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="escape_from_tarkov_intel",
            title=f"Tarkov: {og}",
            url=url, snippet=f"Escape from Tarkov: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tarkov", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def minecraft_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Minecraft player lookup (NameMC JSON)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.ashcon.app/mojang/v2/user/{h}",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        uuid = d.get("uuid") or ""
        username = d.get("username") or h
        url = f"https://namemc.com/profile/{h}"
        snippet = f"Minecraft: {username}"
        if uuid:
            snippet += f" (UUID: {uuid[:8]}...)"
        return ModuleResult(findings=[Finding(
            kind="account", source="minecraft_intel",
            title=f"Minecraft: {username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "minecraft", "value": h,
                  "url": url, "display_name": username, "uuid": uuid},
        )])
    except Exception:
        return ModuleResult()

async def roblox_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Roblox player profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://users.roblox.com/v1/users/search?keyword={h}&limit=1",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = (d.get("data") or [{}])[0]
        if not data:
            return ModuleResult()
        display_name = data.get("displayName") or data.get("name") or h
        user_id = data.get("id") or ""
        url = f"https://www.roblox.com/users/{user_id}/profile" if user_id else f"https://www.roblox.com/"
        snippet = f"Roblox: {display_name}"
        return ModuleResult(findings=[Finding(
            kind="account", source="roblox_intel",
            title=f"Roblox: {display_name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "roblox", "value": h,
                  "url": url, "display_name": display_name, "user_id": str(user_id)},
        )])
    except Exception:
        return ModuleResult()

