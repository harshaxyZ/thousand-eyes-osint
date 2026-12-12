"""Gaming identity and esports platform arms.

Deep gaming profile checks using JSON APIs and og:title extraction
from major gaming networks, leaderboards, and esports platforms.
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


async def steamspy_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SteamSpy API for game library statistics."""
        h = _h(seed)
        # SteamSpy requires numeric Steam ID
        if not h.isdigit():
            return ModuleResult(skipped="steamspy_intel: not a Steam64 ID")
        r = await client.get(
            f"https://steamspy.com/api.php?request=appdetails&appid={h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("name") or h
        owners = d.get("owners") or ""
        positive = d.get("positive") or 0
        negative = d.get("negative") or 0
        url = f"https://store.steampowered.com/app/{h}"
        snippet = f"SteamSpy game {h}: {name}"
        if owners:
            snippet += f" — {owners} owners"
        if positive or negative:
            snippet += f" ({positive}↑ {negative}↓)"
        return ModuleResult(findings=[Finding(
            kind="account", source="steamspy_intel",
            title=f"SteamSpy: {name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "steamspy", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def faceit_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """FACEIT esports platform (CS2/Valorant)."""
        h = _h(seed)
        r = await client.get(
            f"https://open.faceit.com/data/v4/players?nickname={h}",
            headers={"Accept": "application/json",
                     "Authorization": "Bearer FACEIT_FREE"}
        )
        if r.status_code not in (200, 401):
            return ModuleResult()
        # Try public profile page
        url = f"https://www.faceit.com/en/players/{h}"
        r2 = await client.get(url, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        title = _strip(_og(r2.text), " | FACEIT", " - FACEIT")
        if not title or "faceit" in title.lower():
            return ModuleResult()
        # Extract ELO
        elo_m = re.search(r'"faceit_elo"\s*:\s*(\d+)', r2.text)
        snippet = f"FACEIT: {title}"
        if elo_m:
            snippet += f" — ELO {elo_m.group(1)}"
        return ModuleResult(findings=[Finding(
            kind="account", source="faceit_intel",
            title=f"FACEIT: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "faceit", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def esea_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ESEA CS competitive profile."""
        h = _h(seed)
        url = f"https://play.esea.net/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | ESEA", " - ESEA")
        if not title or "esea" in title.lower():
            return ModuleResult()
        snippet = f"ESEA CS profile: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="esea_intel",
            title=f"ESEA: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "esea", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def op_gg_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """OP.GG League of Legends summoner stats."""
        h = _h(seed)
        url = f"https://www.op.gg/summoners/na/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - OP.GG", " | OP.GG")
        if not title or "op.gg" in title.lower():
            return ModuleResult()
        # Extract rank
        rank_m = re.search(r'"tier"\s*:\s*"([^"]+)"', r.text)
        snippet = f"OP.GG LoL: {title}"
        if rank_m:
            snippet += f" — {rank_m.group(1)}"
        return ModuleResult(findings=[Finding(
            kind="account", source="op_gg_intel",
            title=f"OP.GG: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "op_gg", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def tracker_gg_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Tracker.gg multi-game stats tracker."""
        h = _h(seed)
        # Try Valorant first (most popular)
        url = f"https://tracker.gg/valorant/profile/riot/{h}/overview"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            # Try Apex
            url = f"https://tracker.gg/apex/profile/origin/{h}/overview"
            r = await client.get(url, headers=_UA)
            if r.status_code != 200 or len(r.text) < 500:
                return ModuleResult()
        title = _strip(_og(r.text), " | Tracker.gg", " — Tracker.gg", " - Tracker.gg")
        if not title or "tracker.gg" in title.lower():
            return ModuleResult()
        snippet = f"Tracker.gg: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="tracker_gg_intel",
            title=f"Tracker.gg: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tracker_gg", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def aternos_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Aternos Minecraft server hosting profile."""
        h = _h(seed)
        url = f"https://aternos.org/servers/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Aternos", " - Aternos")
        if not title or "aternos" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="aternos_intel",
            title=f"Aternos: {h}",
            url=url,
            snippet=f"Aternos Minecraft server: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "aternos", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def namemc_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """NameMC Minecraft username history."""
        h = _h(seed)
        r = await client.get(
            f"https://namemc.com/profile/{h}",
            headers=_UA
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | NameMC", " - NameMC")
        if not title or "namemc" in title.lower():
            return ModuleResult()
        # Look for UUID
        uuid_m = re.search(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}', r.text, re.I)
        url = f"https://namemc.com/profile/{h}"
        snippet = f"NameMC Minecraft: {title}"
        if uuid_m:
            snippet += f" (UUID: {uuid_m.group(0)})"
        return ModuleResult(findings=[Finding(
            kind="account", source="namemc_intel",
            title=f"NameMC: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "namemc", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

