"""Discord identity OSINT — without login.

Discord doesn't have a public profile API, but we can gather data via:
  1. Disboard.org: public server listings where users are moderators/owners
     - Server name, description, invite link
     - Mod role → implies admin/owner identity
  2. Discord lookup sites that index public servers:
     - discordlookup.com / disboard.org / discordbee.com
  3. Server invite links in bios → server description → server members who mod
  4. Vanity invite URL existence: discord.gg/{handle} → server name
  5. discord.com/users/{id} → avatar (requires user ID, usually from leaks)

Non-login approach: check for Discord server vanity URL with the user's handle.
Many users register a server with their own handle as the vanity URL.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def discord_lookup(client: Client, seed: str) -> ModuleResult:
    """Discord server vanity URL and Disboard moderator lookup."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="discord_lookup: no handle")

    findings: list[Finding] = []

    # 1. Discord vanity invite URL check
    try:
        inv_data = await client.get_json(
            "https://discord.com/api/v9/invites/" + handle,
            params={"with_counts": "true"},
            headers={"User-Agent": "OSINT-audit-selfcheck/1.0"},
            timeout=5.0,
        )
        if isinstance(inv_data, dict) and inv_data.get("guild"):
            guild = inv_data.get("guild") or {}
            guild_name = guild.get("name") or ""
            guild_id = guild.get("id") or ""
            guild_desc = guild.get("description") or ""
            members = inv_data.get("approximate_member_count") or 0
            presence = inv_data.get("approximate_presence_count") or 0

            if guild_name:
                findings.append(Finding(
                    kind="signal", source="discord_lookup",
                    title="Discord server: " + guild_name,
                    url="https://discord.gg/" + handle,
                    snippet="Server: " + guild_name + " members=" + str(members)
                            + " online=" + str(presence),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "discord",
                          "value": guild_name},
                ))
                if guild_desc:
                    findings.append(Finding(
                        kind="identity", source="discord_lookup",
                        title="Discord server desc: " + guild_desc[:80],
                        url="https://discord.gg/" + handle,
                        snippet="Description: " + guild_desc[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "bio", "value": guild_desc[:300]},
                    ))
                    # Extract links from description
                    for link in re.findall(r"https?://[^\s]{5,80}", guild_desc):
                        if "discord" not in link:
                            findings.append(Finding(
                                kind="signal", source="discord_lookup",
                                title="Discord → " + link[:50],
                                url=link,
                                snippet="Link in Discord server description: " + link,
                                evidence="profile_page", tier=2,
                                data={"class": "webmention", "value": link},
                            ))
    except Exception:
        pass

    # 2. Disboard moderator search
    try:
        disboard_resp = await client.get(
            "https://disboard.org/search?keyword=" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if disboard_resp.status_code == 200:
            html = disboard_resp.text
            # Server names
            server_ms = re.findall(r'class="server-name"[^>]*>\s*([^<]{2,60})\s*<', html)
            tag_ms = re.findall(r'class="tag"[^>]*>([^<]{2,30})<', html)

            if server_ms:
                for sname in server_ms[:3]:
                    sname = sname.strip()
                    findings.append(Finding(
                        kind="signal", source="discord_lookup",
                        title="Disboard server: " + sname,
                        url="https://disboard.org/search?keyword=" + handle,
                        snippet="Disboard server matching: " + sname,
                        evidence="profile_page", tier=3,
                        data={"class": "account", "platform": "discord",
                              "value": sname},
                    ))
    except Exception:
        pass

    # 3. DiscordHub user/server search
    try:
        hub_resp = await client.get(
            "https://discordhub.com/user/search/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if hub_resp.status_code == 200:
            html = hub_resp.text
            name_m = re.search(r'<title>([^<]{3,80})</title>', html)
            if name_m and handle.lower() in name_m.group(1).lower():
                findings.append(Finding(
                    kind="signal", source="discord_lookup",
                    title="DiscordHub: " + name_m.group(1)[:60],
                    url="https://discordhub.com/user/search/" + handle,
                    snippet="DiscordHub match: " + name_m.group(1),
                    evidence="profile_page", tier=3,
                    data={"class": "account", "platform": "discord"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="discord_lookup: no Discord data for @" + handle)
    return ModuleResult(findings=findings)
