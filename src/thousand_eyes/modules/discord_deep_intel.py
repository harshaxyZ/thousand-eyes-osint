"""Discord deep intelligence — user lookup, server vanity, Disboard listings.

Sources:
  1. discord.id API: lookup by username → display name, discriminator, snowflake ID, account age
  2. discord.com/invite/{handle}: server vanity invite → server name
  3. disboard.org search: public server listings matching the handle
"""
from __future__ import annotations

import datetime
import re

from ..http import Client
from ..models import Finding, ModuleResult


def _snowflake_to_date(snowflake_id: str) -> str:
    """Convert a Discord snowflake ID to an account creation date."""
    try:
        DISCORD_EPOCH = 1420070400000
        created_ms = (int(snowflake_id) >> 22) + DISCORD_EPOCH
        return datetime.datetime.utcfromtimestamp(created_ms / 1000).strftime("%Y-%m-%d")
    except Exception:
        return ""


async def discord_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Discord: user lookup (ID + display name + account age), server vanity, Disboard."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="discord_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. discord.id API — username lookup
    try:
        resp = await client.get(
            "https://discord.id/api/lookup?id=0&username=" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            data = resp.json()
            user_id = str(data.get("id") or data.get("user_id") or "").strip()
            username = str(data.get("username") or data.get("tag") or "").strip()
            discriminator = str(data.get("discriminator") or "").strip()
            display_name = str(data.get("global_name") or data.get("display_name") or username).strip()
            created = _snowflake_to_date(user_id) if user_id else ""

            if user_id and user_id != "0":
                parts = ["id=" + user_id]
                if display_name and display_name.lower() != handle.lower():
                    parts.append("display_name=" + display_name)
                if discriminator and discriminator not in ("0", ""):
                    parts.append("discriminator=" + discriminator)
                if created:
                    parts.append("created=" + created)

                findings.append(Finding(
                    kind="account", source="discord_deep_intel",
                    title="Discord: " + handle
                          + (" (" + display_name + ")" if display_name and display_name.lower() != handle.lower() else ""),
                    url="https://discord.com/users/" + user_id,
                    snippet="Discord: " + " ".join(parts),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "discord",
                          "value": handle, "discord_id": user_id,
                          "display_name": display_name, "created": created},
                ))
                if display_name and display_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="discord_deep_intel",
                        title="Discord display name: " + display_name,
                        url="https://discord.com/users/" + user_id,
                        snippet="Discord display_name=" + display_name + " id=" + user_id,
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": display_name, "platform": "discord"},
                    ))
    except Exception:
        pass

    # 2. Discord invite vanity URL — server lookup
    try:
        resp2 = await client.get(
            "https://discord.com/invite/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp2.status_code == 200:
            html = resp2.text
            og_m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
                             html, re.IGNORECASE)
            if not og_m:
                og_m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
                                 html, re.IGNORECASE)
            if og_m:
                server_name = og_m.group(1).strip()
                findings.append(Finding(
                    kind="account", source="discord_deep_intel",
                    title="Discord Server: " + server_name,
                    url="https://discord.com/invite/" + handle,
                    snippet="Discord server vanity invite: " + handle + " → " + server_name,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "discord",
                          "value": handle, "server_name": server_name},
                ))
    except Exception:
        pass

    # 3. Disboard server listing search
    try:
        resp3 = await client.get(
            "https://disboard.org/search?keyword=" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp3.status_code == 200:
            html3 = resp3.text
            # Disboard lists server names in various elements
            server_names = re.findall(
                r'class=["\']server-name["\'][^>]*>([^<]{3,80})<', html3)
            if server_names:
                top = server_names[0].strip()
                findings.append(Finding(
                    kind="signal", source="discord_deep_intel",
                    title="Disboard servers matching: " + handle,
                    url="https://disboard.org/search?keyword=" + handle,
                    snippet="Disboard listing: top_server=" + top[:80],
                    evidence="page_check", tier=3,
                    data={"class": "account", "platform": "discord", "value": handle},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="discord_deep_intel: no data for " + handle)
    return ModuleResult(findings=findings)
