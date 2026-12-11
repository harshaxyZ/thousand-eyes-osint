"""Discord intelligence — public servers, bots, profile cross-reference.

Discord profiles are mostly private but have public entry points:
  1. Disboard.org (public server listing):
     GET https://disboard.org/search?keyword={handle}
     Scrape: server name, member count, invite link, tags, description
     Many Discord usernames appear in server descriptions

  2. discord.gg invite links:
     GET https://discord.com/api/v9/invites/{code}?with_counts=true
     Keyless! Returns: guild name, member count, approximate_presence_count
     invite_link in bios → find their Discord servers

  3. Top.gg Discord bot directory:
     GET https://top.gg/api/bots/{bot_id}
     If handle is a bot developer → find their bot on top.gg
     GET https://top.gg/api/users/{user_id} (requires token)

  4. Discordbotlist.com:
     GET https://discordbotlist.com/api/v1/bots/{bot_id}
     Bot profiles include owner Discord ID!

  5. Discord user vanity/profile:
     discord.com/users/{user_id} (requires login)
     Skip

  6. Disboard server search:
     GET https://disboard.org/search?keyword={handle}&language=en
     Returns public server listings that mention handle

  7. Discord lookup via public API:
     GET https://discord.com/api/v9/users/{user_id}
     Not accessible without auth

  8. discord.gg/{handle} vanity URL:
     Some servers use handle as vanity URL
     GET https://discord.gg/{handle} → redirect to invite

  9. Alternative: Search Discord profiles via Google:
     site:discord.com "{handle}" → sometimes shows verified profiles

  10. DiscordHub: https://discordhub.com/user/profile/{handle}
      Not consistently maintained

For this arm: Disboard server search + discord.gg vanity URL check.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def discord_intel(client: Client, seed: str) -> ModuleResult:
    """Discord intelligence via Disboard public search and invite URL analysis."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="discord_intel: no handle")

    findings: list[Finding] = []

    # 1. Disboard server search
    try:
        disboard_resp = await client.get(
            "https://disboard.org/search",
            params={"keyword": handle, "language": "en"},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if disboard_resp.status_code == 200:
            html = disboard_resp.text
            # Extract server listings
            server_names = re.findall(r'class="[^"]*server-name[^"]*"[^>]*>\s*([^<]{2,60})\s*<', html)
            server_members = re.findall(r'([\d,]+)\s+members?', html, re.I)
            server_invites = re.findall(r'href="https://discord\.gg/([^"]{2,20})"', html)

            if server_names:
                findings.append(Finding(
                    kind="signal", source="discord_intel",
                    title="Disboard: " + str(len(server_names)) + " Discord servers match '" + handle + "'",
                    url="https://disboard.org/search?keyword=" + handle,
                    snippet="Discord servers: " + " | ".join(server_names[:3]),
                    evidence="profile_page", tier=2,
                    data={"class": "metric",
                          "value": "discord_server_count=" + str(len(server_names))},
                ))
    except Exception:
        pass

    # 2. discord.gg vanity URL (server uses handle as vanity)
    try:
        invite_resp = await client.get_json(
            "https://discord.com/api/v9/invites/" + handle,
            params={"with_counts": "true"},
            headers={"User-Agent": "DiscordBot/1.0"},
            timeout=4.0,
        )
        if isinstance(invite_resp, dict) and invite_resp.get("guild"):
            guild = invite_resp.get("guild") or {}
            guild_name = guild.get("name") or ""
            member_count = invite_resp.get("approximate_member_count") or ""
            presence = invite_resp.get("approximate_presence_count") or ""

            if guild_name:
                findings.append(Finding(
                    kind="account", source="discord_intel",
                    title="Discord server: " + guild_name
                          + (" (" + str(member_count) + " members)" if member_count else ""),
                    url="https://discord.gg/" + handle,
                    snippet="Discord guild=" + guild_name + " members=" + str(member_count)
                            + " online=" + str(presence),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "discord_server"},
                ))
    except Exception:
        pass

    # 3. DiscordLookup.app (public user lookup)
    try:
        dl_resp = await client.get(
            "https://discordlookup.mesalytic.moe/v1/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=3.0,
        )
        if dl_resp.status_code == 200:
            dl_data = dl_resp.json()
            if dl_data.get("username"):
                dl_username = dl_data.get("username") or ""
                dl_global = dl_data.get("global_name") or ""
                dl_created = (dl_data.get("created_at") or "")[:10]
                findings.append(Finding(
                    kind="account", source="discord_intel",
                    title="Discord: @" + dl_username
                          + (" (" + dl_global + ")" if dl_global and dl_global != dl_username else "")
                          + (" | joined " + dl_created if dl_created else ""),
                    url="https://discord.com/users/" + handle,
                    snippet="Discord: username=" + dl_username + " global_name=" + dl_global
                            + " created=" + dl_created,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "discord"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="discord_intel: no Discord data for: " + handle)
    return ModuleResult(findings=findings)
