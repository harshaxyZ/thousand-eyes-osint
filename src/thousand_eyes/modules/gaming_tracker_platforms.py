"""Gaming tracker platform arm — IGN, GameSpot, Backloggd, HowLongToBeat,
GiantBomb, Raptr, Exophase, PSNProfiles deep, TrueTrophies, TrueAchievements,
RetroAchievements, Destructoid.

Gaming profile trackers expose real usernames, playtime data and cross-platform IDs.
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


async def ign_user(client: Client, seed: str) -> ModuleResult:
    """IGN: gaming media — user profile page existence check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="ign_user: no handle")

    url = f"https://www.ign.com/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - IGN", " | IGN"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("ign", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ign_user",
            title=f"IGN: {handle}",
            url=url,
            snippet=f"IGN gaming media profile: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "ign_user",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def gamespot_user(client: Client, seed: str) -> ModuleResult:
    """GameSpot: gaming media — og:title exposes user name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gamespot_user: no handle")

    url = f"https://www.gamespot.com/profile/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - GameSpot", " | GameSpot"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("gamespot", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gamespot_user",
            title=f"GameSpot: {handle}",
            url=url,
            snippet=f"GameSpot gaming profile: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "gamespot_user",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def destructoid_user(client: Client, seed: str) -> ModuleResult:
    """Destructoid: gaming blog — community member profile check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="destructoid_user: no handle")

    url = f"https://www.destructoid.com/profile/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code == 200 and handle.lower() in r.text.lower():
            title = _og(r.text)
            for suf in [" - Destructoid", " | Destructoid"]:
                if suf.lower() in title.lower():
                    title = title[:title.lower().rfind(suf.lower())].strip()
            if not title:
                title = handle
            return ModuleResult(findings=[Finding(
                kind="account", source="destructoid_user",
                title=f"Destructoid: {handle}",
                url=url,
                snippet=f"Destructoid gaming community profile: {title}",
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "destructoid_user",
                      "value": handle, "url": url, "display_name": title},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()


async def backloggd(client: Client, seed: str) -> ModuleResult:
    """Backloggd: game collection tracker — og:title exposes gamer name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="backloggd: no handle")

    url = f"https://www.backloggd.com/u/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - Backloggd", " | Backloggd"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("backloggd", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="backloggd",
            title=f"Backloggd: {handle}",
            url=url,
            snippet=f"Backloggd game collection: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "backloggd",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def howlongtobeat(client: Client, seed: str) -> ModuleResult:
    """HowLongToBeat: game completion tracker — og:title exposes real name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="howlongtobeat: no handle")

    url = f"https://howlongtobeat.com/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - HowLongToBeat", " | HowLongToBeat"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("howlongtobeat", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="howlongtobeat",
            title=f"HowLongToBeat: {handle}",
            url=url,
            snippet=f"HowLongToBeat game completion profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "howlongtobeat",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def giantbomb_user(client: Client, seed: str) -> ModuleResult:
    """Giant Bomb: gaming wiki/media — og:title exposes user name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="giantbomb_user: no handle")

    url = f"https://www.giantbomb.com/profile/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - Giant Bomb", " | Giant Bomb"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("giant bomb", "giantbomb", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="giantbomb_user",
            title=f"Giant Bomb: {handle}",
            url=url,
            snippet=f"Giant Bomb gaming wiki profile: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "giantbomb_user",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def raptr_profile(client: Client, seed: str) -> ModuleResult:
    """Raptr: gaming social network — legacy profile check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="raptr_profile: no handle")

    url = f"https://raptr.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code == 200 and handle.lower() in r.text.lower():
            title = _og(r.text)
            for suf in [" - Raptr", " | Raptr"]:
                if suf.lower() in title.lower():
                    title = title[:title.lower().rfind(suf.lower())].strip()
            if not title:
                title = handle
            return ModuleResult(findings=[Finding(
                kind="account", source="raptr_profile",
                title=f"Raptr: {handle}",
                url=url,
                snippet=f"Raptr gaming social network profile: {title}",
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "raptr_profile",
                      "value": handle, "url": url, "display_name": title},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()


async def exophase(client: Client, seed: str) -> ModuleResult:
    """Exophase: multi-platform achievement tracker — og:title exposes real name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="exophase: no handle")

    url = f"https://www.exophase.com/user/{handle}/games/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - Exophase", " | Exophase"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("exophase", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="exophase",
            title=f"Exophase: {handle}",
            url=url,
            snippet=f"Exophase multi-platform achievement tracker: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "exophase",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def psn_profiles_deep(client: Client, seed: str) -> ModuleResult:
    """PSNProfiles: PlayStation trophy tracker — og:title exposes real PSN name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="psn_profiles_deep: no handle")

    url = f"https://psnprofiles.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        # Format: "Name's Profile - PSNProfiles.com"
        for suf in [" - PSNProfiles.com", " - PSNProfiles", " | PSNProfiles"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        # Strip "'s Profile"
        title = re.sub(r"'s Profile$", "", title, flags=re.I).strip()
        if not title or title.lower() in ("psnprofiles", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="psn_profiles_deep",
            title=f"PSNProfiles: {handle}",
            url=url,
            snippet=f"PSNProfiles PlayStation trophy tracker: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "psn_profiles_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def truetrophies(client: Client, seed: str) -> ModuleResult:
    """TrueTrophies: PlayStation trophy community — og:title exposes real name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="truetrophies: no handle")

    url = f"https://www.truetrophies.com/gamer/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - TrueTrophies", " | TrueTrophies"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("truetrophies", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="truetrophies",
            title=f"TrueTrophies: {handle}",
            url=url,
            snippet=f"TrueTrophies PlayStation community: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "truetrophies",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def trueachievements(client: Client, seed: str) -> ModuleResult:
    """TrueAchievements: Xbox achievement community — og:title exposes real name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="trueachievements: no handle")

    url = f"https://www.trueachievements.com/gamer/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - TrueAchievements", " | TrueAchievements"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("trueachievements", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="trueachievements",
            title=f"TrueAchievements: {handle}",
            url=url,
            snippet=f"TrueAchievements Xbox community: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "trueachievements",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def retroachievements(client: Client, seed: str) -> ModuleResult:
    """RetroAchievements: retro game achievement tracker — JSON API exposes real name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="retroachievements: no handle")

    # Keyless public API
    api_url = (
        f"https://retroachievements.org/API/API_GetUserProfile.php"
        f"?z=user&y=&u={handle}"
    )
    try:
        r = await client.get(api_url, headers={"Accept": "application/json"})
        if r.status_code == 200:
            data = r.json() if hasattr(r, "json") else {}
            username = (data or {}).get("User") or handle
            points = (data or {}).get("TotalPoints") or 0
            if username:
                profile_url = f"https://retroachievements.org/user/{username}"
                return ModuleResult(findings=[Finding(
                    kind="account", source="retroachievements",
                    title=f"RetroAchievements: {username}",
                    url=profile_url,
                    snippet=f"RetroAchievements retro gamer (points: {points})",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "retroachievements",
                          "value": username, "url": profile_url, "points": points},
                )])
    except Exception:
        pass

    # HTML fallback
    html_url = f"https://retroachievements.org/user/{handle}"
    try:
        r2 = await client.get(html_url)
        if r2.status_code == 200:
            title = _og(r2.text)
            for suf in [" - RetroAchievements", " | RetroAchievements"]:
                if suf.lower() in title.lower():
                    title = title[:title.lower().rfind(suf.lower())].strip()
            if title and title.lower() not in ("retroachievements", ""):
                return ModuleResult(findings=[Finding(
                    kind="account", source="retroachievements",
                    title=f"RetroAchievements: {handle}",
                    url=html_url,
                    snippet=f"RetroAchievements retro gaming profile: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "retroachievements",
                          "value": handle, "url": html_url, "display_name": title},
                )])
    except Exception:
        pass

    return ModuleResult()
