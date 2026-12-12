"""New gaming platform arms — Riot Games, Battle.net, Epic, Origin, Ubisoft, GOG, itch.io,
FACEIT, Chess.com deep, Speedrun.com, Xbox gamertag lookup.

Each function takes a handle seed and returns a ModuleResult.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_OG_TITLE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', re.I)
_OG_TITLE2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', re.I)


def _og(text: str) -> str:
    m = _OG_TITLE.search(text) or _OG_TITLE2.search(text)
    return m.group(1).strip() if m else ""


async def riot_games(client: Client, seed: str) -> ModuleResult:
    """Riot Games profile via tracker.gg — Valorant/LoL stats page."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="riot_games: no handle")

    # tracker.gg uses handle#tag format; accept either
    url = f"https://tracker.gg/valorant/profile/riot/{handle}/overview"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Valorant Tracker", " | Valorant Tracker", " — Tracker.gg"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="riot_games",
            title=f"Riot Games: {handle}",
            url=url,
            snippet=f"Valorant/Riot Games profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "riot_games",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def battle_net(client: Client, seed: str) -> ModuleResult:
    """Battle.net / Overwatch career page — checks for 200 vs 404."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="battle_net: no handle")

    url = f"https://overwatch.blizzard.com/en-us/career/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            # fall back to <title>
            m = re.search(r"<title[^>]*>([^<]+)</title>", r.text, re.I)
            title = m.group(1).strip() if m else handle
        for suffix in [" - Overwatch", "| Overwatch", " – Overwatch"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        profile_url = f"https://overwatch.blizzard.com/en-us/career/{handle}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="battle_net",
            title=f"Battle.net: {handle}",
            url=profile_url,
            snippet=f"Battle.net/Overwatch career: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "battle_net",
                  "value": handle, "url": profile_url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def epic_games(client: Client, seed: str) -> ModuleResult:
    """Epic Games / Fortnite profile via fortnitetracker.com."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="epic_games: no handle")

    url = f"https://fortnitetracker.com/profile/all/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Fortnite Tracker", "| Fortnite Tracker"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="epic_games",
            title=f"Epic Games: {handle}",
            url=url,
            snippet=f"Epic Games/Fortnite profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "epic_games",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def ubisoft_connect(client: Client, seed: str) -> ModuleResult:
    """Ubisoft Connect profile via stats.cc."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="ubisoft_connect: no handle")

    url = f"https://stats.cc/profiles/PC/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Stats.cc", " | Stats.cc"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ubisoft_connect",
            title=f"Ubisoft Connect: {handle}",
            url=url,
            snippet=f"Ubisoft Connect profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ubisoft_connect",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def gog_galaxy(client: Client, seed: str) -> ModuleResult:
    """GOG Galaxy profile page — checks for 200 and og:title."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gog_galaxy: no handle")

    url = f"https://www.gog.com/u/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        for suffix in [" - GOG.com", " | GOG.com"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gog_galaxy",
            title=f"GOG Galaxy: {handle}",
            url=url,
            snippet=f"GOG Galaxy profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gog_galaxy",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def itch_io_deep(client: Client, seed: str) -> ModuleResult:
    """itch.io deep profile — checks subdomain og:title."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="itch_io_deep: no handle")

    url = f"https://{handle}.itch.io/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        # og:title format: "{Name} - itch.io"
        for suffix in [" - itch.io", " | itch.io"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title or title.lower() == "itch.io":
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="itch_io_deep",
            title=f"itch.io: {handle}",
            url=url,
            snippet=f"itch.io game developer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "itch_io_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def faceit_deep(client: Client, seed: str) -> ModuleResult:
    """FACEIT esports profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="faceit_deep: no handle")

    url = f"https://www.faceit.com/en/players/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - FACEIT", " | FACEIT"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="faceit_deep",
            title=f"FACEIT: {handle}",
            url=url,
            snippet=f"FACEIT esports profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "faceit_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def chess_deep(client: Client, seed: str) -> ModuleResult:
    """Chess.com deep profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="chess_deep: no handle")

    url = f"https://www.chess.com/member/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "page not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Chess.com", " | Chess.com", " (@{})".format(handle)]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="chess_deep",
            title=f"Chess.com: {handle}",
            url=url,
            snippet=f"Chess.com profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "chess_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def speedrun_com(client: Client, seed: str) -> ModuleResult:
    """Speedrun.com user profile — 200 vs 404 + og:title."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="speedrun_com: no handle")

    url = f"https://www.speedrun.com/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - speedrun.com", " | speedrun.com"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="speedrun_com",
            title=f"Speedrun.com: {handle}",
            url=url,
            snippet=f"Speedrun.com runner profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "speedrun_com",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def gamertag_lookup(client: Client, seed: str) -> ModuleResult:
    """Xbox gamertag lookup via xboxgamertag.com."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gamertag_lookup: no handle")

    url = f"https://xboxgamertag.com/search/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "search" in title.lower():
            return ModuleResult()
        for suffix in [" | Xbox Gamertag", " - Xbox Gamertag", " | XboxGamertag.com"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        profile_url = f"https://account.xbox.com/en-US/Profile?gamertag={handle}"
        return ModuleResult(findings=[Finding(
            kind="account", source="gamertag_lookup",
            title=f"Xbox: {handle}",
            url=profile_url,
            snippet=f"Xbox gamertag profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gamertag_lookup",
                  "value": handle, "url": profile_url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
