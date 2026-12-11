"""Discord intelligence — public server discovery, bot profiles, Disboard.

Discord OSINT sources (keyless/public):

  1. DISBOARD.org (public server listing):
     GET https://disboard.org/servers/tag/{handle}
     GET https://disboard.org/search?keyword={name}
     Returns: list of public servers related to keyword
     Server info: invite link, member count, description, tags

  2. Discord lookup (public endpoint):
     GET https://discord.com/api/v9/invites/{invite_code}
     Returns: server name, member count, server icon, description!
     (Used for PUBLIC invite codes only)

  3. DiscordHub (server listing):
     GET https://discordhub.com/user/profile/{user_id}
     GET https://discordhub.com/servers

  4. Top.gg (Discord bot directory):
     GET https://top.gg/user/{user_id}
     GET https://top.gg/servers/{server_id}
     og:title: "{Full Name}'s Profile | Top.gg"
     og:description: "Member since ..."

  5. DiscordBee:
     GET https://discordbee.com/servers/{server_id}

  6. Discord.me:
     GET https://discord.me/{server_name}
     Returns: server info, invite link

  7. DiscordServers.com:
     GET https://discordservers.com/server/{server_id}

  8. Discords.com:
     GET https://discords.com/servers/{server_id}

  9. Discord BIO (custom profile pages):
     GET https://discord.bio/p/{handle}
     og:title: "Full Name (@{handle}) - Discord.bio"
     og:description: "about me"
     Contains: location, gender, birthday (!) linked accounts!
     → This is GOLD — people put real info on their Discord bio!

  10. Lanyard API:
      GET https://api.lanyard.rest/v1/users/{discord_user_id}
      Returns: Discord presence, Spotify listening (now playing!)
      (Requires knowing the Discord user ID)

STRATEGY: discord.bio (GOLD!), Disboard server search, top.gg
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def discord_intel(client: Client, seed: str) -> ModuleResult:
    """Discord intel: discord.bio (real name/links!), Disboard server search."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="discord_intel: no handle")

    findings: list[Finding] = []

    # 1. Discord.bio — custom Discord profile pages (GOLD source!)
    try:
        dbio_resp = await client.get(
            "https://discord.bio/p/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dbio_resp.status_code == 200:
            html = dbio_resp.text

            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # discord.bio title: "Full Name (@handle) - Discord.bio"
            dbio_name_m = re.match(r'^(.+?)\s*\(@', og_title)
            dbio_name = dbio_name_m.group(1).strip() if dbio_name_m else ""

            if og_title and "discord.bio" not in og_title.lower()[:5]:
                findings.append(Finding(
                    kind="account", source="discord_intel",
                    title="Discord.bio: " + (dbio_name or og_title[:50]),
                    url="https://discord.bio/p/" + handle,
                    snippet="discord.bio: title=" + og_title + (" bio=" + og_desc[:50] if og_desc else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "discord"},
                ))

                if dbio_name and dbio_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="discord_intel",
                        title="Discord.bio real name: " + dbio_name,
                        url="https://discord.bio/p/" + handle,
                        snippet="discord.bio: og_title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": dbio_name},
                    ))

                # Extract info from bio description — location, gender, links
                if og_desc:
                    email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', og_desc)
                    if email_m:
                        email = email_m.group(0).lower()
                        if "noreply" not in email:
                            findings.append(Finding(
                                kind="identity", source="discord_intel",
                                title="Discord.bio email: " + email,
                                url="https://discord.bio/p/" + handle,
                                snippet="discord.bio bio: " + email,
                                evidence="profile_page", tier=1,
                                data={"class": "email", "value": email},
                                emit_lead={"kind": "email", "value": email},
                            ))

                    # Location in bio
                    loc_m = re.search(r'(?:location|from|lives in)[:\s]+([A-Za-z ,]{3,40})', og_desc, re.I)
                    if loc_m:
                        location = loc_m.group(1).strip()
                        findings.append(Finding(
                            kind="identity", source="discord_intel",
                            title="Discord.bio location: " + location,
                            url="https://discord.bio/p/" + handle,
                            snippet="discord.bio bio location=" + location,
                            evidence="profile_page", tier=1,
                            data={"class": "location", "value": location},
                        ))
    except Exception:
        pass

    # 2. Discord.bio API (JSON endpoint, more data!)
    try:
        dbio_api = await client.get_json(
            "https://api.discord.bio/v1/user/details/" + handle,
        )
        if isinstance(dbio_api, dict):
            payload = dbio_api.get("payload") or {}
            user = payload.get("user") or {}
            profile = payload.get("profile") or {}

            discord_tag = user.get("discord") or {}
            user_tag = str(discord_tag.get("tag", ""))
            user_id = str(discord_tag.get("id", ""))
            full_name = profile.get("name") or profile.get("display_name") or ""
            bio = profile.get("description") or ""
            location = profile.get("location") or ""
            gender = profile.get("gender") or ""
            birthday = profile.get("birthday") or ""
            website = profile.get("website") or ""
            email = profile.get("email") or ""

            if user_id or full_name:
                snippet = "discord.bio API: " + " ".join(filter(None, [
                    "id=" + user_id if user_id else "",
                    "tag=" + user_tag if user_tag else "",
                    "name=" + full_name if full_name else "",
                    "loc=" + location if location else "",
                ]))[:120]

                findings.append(Finding(
                    kind="account", source="discord_intel",
                    title="Discord: @" + handle + (" (" + full_name + ")" if full_name else "")
                          + (" #" + user_id if user_id else ""),
                    url="https://discord.bio/p/" + handle,
                    snippet=snippet,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "discord",
                          "discord_id": user_id, "discord_tag": user_tag},
                ))

                if full_name and full_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="discord_intel",
                        title="Discord real name: " + full_name,
                        url="https://discord.bio/p/" + handle,
                        snippet="discord.bio API name=" + full_name,
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": full_name},
                    ))

                if location:
                    findings.append(Finding(
                        kind="identity", source="discord_intel",
                        title="Discord location: " + location,
                        url="https://discord.bio/p/" + handle,
                        snippet="discord.bio API location=" + location,
                        evidence="api_check", tier=1,
                        data={"class": "location", "value": location},
                    ))

                if birthday:
                    findings.append(Finding(
                        kind="identity", source="discord_intel",
                        title="Discord birthday: " + birthday,
                        url="https://discord.bio/p/" + handle,
                        snippet="discord.bio API birthday=" + birthday,
                        evidence="api_check", tier=1,
                        data={"class": "dob", "value": birthday},
                    ))

                if email:
                    findings.append(Finding(
                        kind="identity", source="discord_intel",
                        title="Discord.bio email: " + email,
                        url="https://discord.bio/p/" + handle,
                        snippet="discord.bio API email=" + email,
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))

                if website:
                    findings.append(Finding(
                        kind="signal", source="discord_intel",
                        title="Discord website: " + website[:50],
                        url=website,
                        snippet="discord.bio API website=" + website,
                        evidence="api_check", tier=1,
                        data={"class": "url", "value": website},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="discord_intel: no Discord data for: @" + handle)
    return ModuleResult(findings=findings)
