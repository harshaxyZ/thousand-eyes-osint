"""Gaming platform intelligence — Steam, PlayStation, Xbox, Battle.net, Epic Games, etc.

Gamers often use their real names or cross-platform handles consistently.
Gaming profiles reveal: real name, location, games played, friends list, achievements.

Sources:
  1. Steam (keyless!):
     Vanity URL → SteamID64:
     GET https://steamcommunity.com/id/{handle}/?xml=1
     Returns XML: steamID64, steamID (handle), onlineState, stateMessage, privacyState,
                  avatarIcon, avatarMedium, avatarFull, vacBanned, tradeBanState,
                  memberSince, steamRating, hoursPlayed2Wk, headline, location, realname!

  2. Xbox/Microsoft (keyless!):
     GET https://www.xbox.com/en-US/Social/page/mygamertag/{handle}
     Returns og: tags with gamerscore, games, etc.

  3. PSN (PlayStation):
     GET https://psnprofiles.com/{handle}
     PSN Profiles site (keyless! — has real PSN data):
     og:title: "{handle} PSN Profile – PSNProfiles.com"
     Returns: level, trophies, games played — from PSNProfiles aggregator

  4. Battle.net/Blizzard:
     GET https://overwatch.blizzard.com/en-us/career/{handle}/
     Returns: JSON with player data

  5. Epic Games:
     GET https://epic-games-tracker.vercel.app/api/profile/{handle}
     Various trackers

  6. Roblox (keyless!):
     GET https://users.roblox.com/v1/users/search?keyword={handle}&limit=10
     Returns: users array with id, name, displayName!
     GET https://users.roblox.com/v1/users/{id}
     Returns: description (bio!), created, isBanned, externalAppDisplayName, hasVerifiedBadge, name, displayName

  7. Minecraft:
     GET https://api.mojang.com/users/profiles/minecraft/{handle}
     Returns: id (UUID), name (exact case)

  8. LoL (League of Legends):
     GET https://www.op.gg/summoners/na/{handle}
     og: tags with rank, tier, games played

STRATEGY: Steam XML (realname + location + memberSince!), Roblox API (displayName!), Minecraft UUID, PSNProfiles (trophy level!)
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from ..http import Client
from ..models import Finding, ModuleResult


async def gaming_intel(client: Client, seed: str) -> ModuleResult:
    """Gaming intel: Steam XML (realname + location!), Roblox API (displayName!), Minecraft, PSNProfiles."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_intel: no handle")

    findings: list[Finding] = []

    # 1. Steam vanity URL (XML — realname + location!)
    try:
        steam_resp = await client.get(
            "https://steamcommunity.com/id/" + handle + "/?xml=1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if steam_resp.status_code == 200 and "<steamID64>" in steam_resp.text:
            root = ET.fromstring(steam_resp.text)
            steam_id64 = root.findtext("steamID64") or ""
            steam_id = root.findtext("steamID") or ""
            real_name = root.findtext("realname") or ""
            location = root.findtext("location") or ""
            member_since = root.findtext("memberSince") or ""
            headline = root.findtext("headline") or ""
            hours_2wk = root.findtext("hoursPlayed2Wk") or ""
            privacy = root.findtext("privacyState") or ""
            vac_banned = root.findtext("vacBanned") or ""

            if steam_id or real_name:
                findings.append(Finding(
                    kind="identity" if real_name else "account",
                    source="gaming_intel",
                    title="Steam: " + (handle or steam_id)
                          + (" → " + real_name if real_name else "")
                          + (" [" + location + "]" if location else ""),
                    url="https://steamcommunity.com/id/" + handle,
                    snippet="Steam: handle=" + (steam_id or handle)
                            + (" real_name=" + real_name if real_name else "")
                            + (" location=" + location if location else "")
                            + (" member_since=" + member_since if member_since else "")
                            + (" headline=" + headline[:30] if headline else "")
                            + (" vac_banned=YES" if vac_banned == "1" else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity" if real_name else "account",
                          "platform": "steam",
                          "value": handle,
                          "steam_id64": steam_id64,
                          "real_name": real_name,
                          "location": location},
                ))
    except Exception:
        pass

    # 2. Roblox search API (keyless! — displayName != username = real name clue!)
    try:
        roblox_data = await client.get_json(
            "https://users.roblox.com/v1/users/search?keyword=" + handle + "&limit=5",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(roblox_data, dict):
            users = roblox_data.get("data") or []
            for user in users[:2]:
                if not isinstance(user, dict):
                    continue
                u_name = user.get("name") or ""
                u_display = user.get("displayName") or ""
                u_id = user.get("id") or 0

                if u_name.lower() == handle.lower():
                    findings.append(Finding(
                        kind="signal", source="gaming_intel",
                        title="Roblox: @" + u_name
                              + (" → " + u_display if u_display != u_name else ""),
                        url="https://www.roblox.com/users/" + str(u_id) + "/profile",
                        snippet="Roblox: username=" + u_name
                                + (" display_name=" + u_display if u_display != u_name else "")
                                + (" id=" + str(u_id)),
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "roblox",
                              "value": u_name,
                              "display_name": u_display},
                    ))
                    break
    except Exception:
        pass

    # 3. Minecraft username → UUID (confirms account)
    try:
        mc_data = await client.get_json(
            "https://api.mojang.com/users/profiles/minecraft/" + handle,
        )
        if isinstance(mc_data, dict) and mc_data.get("id"):
            mc_id = mc_data.get("id") or ""
            mc_name = mc_data.get("name") or handle
            findings.append(Finding(
                kind="signal", source="gaming_intel",
                title="Minecraft: @" + mc_name + " (UUID: " + mc_id[:8] + "...)",
                url="https://namemc.com/profile/" + mc_name,
                snippet="Minecraft: username=" + mc_name + " uuid=" + mc_id,
                evidence="api_check", tier=2,
                data={"class": "account", "platform": "minecraft",
                      "value": mc_name, "uuid": mc_id},
            ))
    except Exception:
        pass

    # 4. PSNProfiles (keyless! — trophy level, games, real PSN data)
    try:
        psn_resp = await client.get(
            "https://psnprofiles.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if psn_resp.status_code == 200:
            html = psn_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            if og_title and "PSN" in og_title and "PSNProfiles" in og_title:
                # Format: "{handle} PSN Profile – PSNProfiles.com" or with level/trophies
                psn_name = og_title.replace("PSN Profile", "").replace("– PSNProfiles.com", "").strip().rstrip("-").strip()
                # Look for trophy level in page
                lvl_m = re.search(r'Level.*?(\d+)', html[:2000], re.IGNORECASE)
                level = lvl_m.group(1) if lvl_m else ""

                findings.append(Finding(
                    kind="signal", source="gaming_intel",
                    title="PlayStation Network: @" + psn_name
                          + (" (Level " + level + ")" if level else ""),
                    url="https://psnprofiles.com/" + handle,
                    snippet="PSNProfiles: psn_id=" + psn_name
                            + (" trophy_level=" + level if level else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "psn", "value": handle},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gaming_intel: no gaming data for @" + handle)
    return ModuleResult(findings=findings)
