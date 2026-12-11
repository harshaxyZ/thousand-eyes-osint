"""Gaming platform deep OSINT — Steam extended, Roblox, Xbox, PlayStation, Riot.

Gamers use the same username across ALL platforms — it's the most stable
identifier in this demographic. Gaming profiles often have:
  - Real name (Steam lets you set it)
  - Country / location
  - Age (from game play patterns)
  - Social links
  - Chat handles → Discord, etc.
  - Purchase history timestamps → timezone
  - Game genres → interests

Platforms:
  - Steam (extended): community search, reviews, real name
  - Roblox: users API, profile description
  - Xbox: GamerTag lookup via Xbox API (keyless search)
  - PlayStation: PSN API (keyless search)
  - Riot Games: Riot ID lookup (Valorant/LoL)
  - Epic Games: namecheck via store API
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def gaming_deep(client: Client, seed: str) -> ModuleResult:
    """Deep gaming platform OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_deep: no handle")

    findings: list[Finding] = []

    # 1. Roblox user search
    try:
        roblox_search = await client.post_json(
            "https://users.roblox.com/v1/usernames/users",
            json={"usernames": [handle], "excludeBannedUsers": False},
            headers={"Content-Type": "application/json"},
            timeout=5.0,
        )
        roblox_users = (roblox_search or {}).get("data") or []
        if roblox_users:
            roblox_user = roblox_users[0]
            roblox_id = roblox_user.get("id") or ""
            roblox_name = roblox_user.get("name") or ""
            roblox_display = roblox_user.get("displayName") or ""
            roblox_url = "https://www.roblox.com/users/" + str(roblox_id) + "/profile"

            findings.append(Finding(
                kind="account", source="gaming_deep",
                title="Roblox: " + roblox_name,
                url=roblox_url,
                snippet=("id=" + str(roblox_id) + " display=" + roblox_display),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "roblox",
                      "constellation": ["roblox"]},
            ))

            # Fetch full profile
            if roblox_id:
                try:
                    profile = await client.get_json(
                        "https://users.roblox.com/v1/users/" + str(roblox_id),
                        timeout=5.0,
                    )
                    bio = (profile or {}).get("description") or ""
                    created = (profile or {}).get("created") or ""
                    if bio:
                        findings.append(Finding(
                            kind="identity", source="gaming_deep",
                            title="Roblox bio: " + bio[:80],
                            url=roblox_url,
                            snippet="bio=" + bio[:200],
                            evidence="profile_page", tier=2,
                            data={"class": "bio", "value": bio[:300]},
                        ))
                        # Look for Discord tag, links in bio
                        discord_m = re.search(r"\b(\w{3,32}#\d{4})\b", bio)
                        if discord_m:
                            findings.append(Finding(
                                kind="identity", source="gaming_deep",
                                title="Roblox bio Discord: " + discord_m.group(1),
                                url=roblox_url,
                                snippet="Discord tag in Roblox bio: " + discord_m.group(1),
                                evidence="profile_page", tier=2,
                                data={"class": "handle", "value": discord_m.group(1),
                                      "platform": "discord"},
                            ))
                        links = re.findall(r"https?://\S+", bio)
                        for link in links[:2]:
                            link = link.rstrip(".,)")
                            findings.append(Finding(
                                kind="signal", source="gaming_deep",
                                title="Roblox bio link: " + link[:60],
                                url=link,
                                snippet="Link in Roblox bio: " + link,
                                evidence="profile_page", tier=2,
                                data={"class": "webmention", "value": link},
                            ))
                    if created:
                        findings.append(Finding(
                            kind="signal", source="gaming_deep",
                            title="Roblox account created: " + created[:10],
                            url=roblox_url,
                            snippet="Roblox join date: " + created[:10],
                            evidence="profile_page", tier=3,
                            data={"class": "metric", "value": "Roblox joined: " + created[:10],
                                  "field": "history"},
                        ))
                except Exception:
                    pass
    except Exception:
        pass

    # 2. Xbox GamerTag
    try:
        resp = await client.get(
            "https://xboxapi.com/v2/xuid/" + handle,
            timeout=5.0,
        )
        if resp.status_code == 200 and resp.text.strip().isdigit():
            xuid = resp.text.strip()
            findings.append(Finding(
                kind="account", source="gaming_deep",
                title="Xbox: " + handle + " (XUID=" + xuid + ")",
                url="https://www.xbox.com/en-US/play/user/" + handle,
                snippet="Xbox GamerTag found, XUID=" + xuid,
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "xbox",
                      "constellation": ["xbox"]},
            ))
    except Exception:
        pass

    # 3. Steam community username search
    try:
        resp = await client.get(
            "https://steamcommunity.com/id/" + handle,
            params={"xml": "1"},
            timeout=5.0,
        )
        if resp.status_code == 200 and "<steamID64>" in resp.text:
            steam_id_m = re.search(r"<steamID64>(\d+)</steamID64>", resp.text)
            steam_name_m = re.search(r"<steamID><!.*?]]>(.*?)<!", resp.text)
            real_name_m = re.search(r"<realname><!.*?]]>(.*?)<!", resp.text)
            location_m = re.search(r"<location><!.*?]]>(.*?)<!", resp.text)
            summary_m = re.search(r"<summary><!.*?]]>(.*?)<!", resp.text, re.DOTALL)

            steam_id = (steam_id_m.group(1) if steam_id_m else "")
            steam_name = (steam_name_m.group(1).strip() if steam_name_m else handle)
            real_name = (real_name_m.group(1).strip() if real_name_m else "")
            location = (location_m.group(1).strip() if location_m else "")
            summary = (summary_m.group(1).strip() if summary_m else "")
            steam_url = "https://steamcommunity.com/id/" + handle

            findings.append(Finding(
                kind="account", source="gaming_deep",
                title="Steam: " + steam_name + ((" (" + real_name + ")") if real_name else ""),
                url=steam_url,
                snippet="Steam id=" + steam_id + " real=" + real_name + " location=" + location,
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "steam",
                      "constellation": ["steam"]},
            ))
            if real_name:
                findings.append(Finding(
                    kind="identity", source="gaming_deep",
                    title="Steam real name: " + real_name,
                    url=steam_url,
                    snippet="Steam profile realname=" + real_name,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": real_name},
                ))
            if location:
                findings.append(Finding(
                    kind="identity", source="gaming_deep",
                    title="Steam location: " + location,
                    url=steam_url,
                    snippet="Steam profile location=" + location,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": location},
                ))
    except Exception:
        pass

    # 4. Epic Games / Fortnite player lookup
    try:
        epic_resp = await client.get(
            "https://www.epicgames.com/id/api/reputation",
            params={"id": handle},
            timeout=5.0,
        )
        # If 200, account exists
        if epic_resp.status_code == 200:
            findings.append(Finding(
                kind="account", source="gaming_deep",
                title="Epic Games account found: " + handle,
                url="https://www.epicgames.com/store/en-US/",
                snippet="Epic Games / Fortnite account exists for: " + handle,
                evidence="profile_page", tier=3,
                data={"class": "account", "platform": "epic_games",
                      "constellation": ["epic", "fortnite"]},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gaming_deep: no gaming profiles found for @" + handle)
    return ModuleResult(findings=findings)
