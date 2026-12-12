"""Steam community profile OSINT — display name, location, game count.

Steam community profiles at steamcommunity.com/id/{handle} are public by default.
og:title contains "{Display Name} :: {Persona Name} :: Steam Community" or similar.
The profile page also shows real location if the user has set it.
Steam also provides a public search at steamcommunity.com/search/users.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


async def steam_gaming_intel(client: Client, seed: str) -> ModuleResult:
    """Steam community profile: display name, location, game count."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="steam_gaming_intel: no handle")

    findings: list[Finding] = []

    # 1. Steam community vanity URL profile
    try:
        profile_url = f"https://steamcommunity.com/id/{handle}/"
        resp = await client.get(
            profile_url,
            headers={"User-Agent": _UA, "Accept-Language": "en-US,en;q=0.9"},
        )
        if resp.status_code == 200:
            html = resp.text

            # og:title: "{Display Name} :: Steam" or "{Display Name} :: Steam Community"
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            # Remove trailing ":: Steam" or ":: Steam Community"
            display_name = re.sub(r'\s*::\s*Steam(?:\s+Community)?\s*$', '', og_title, flags=re.IGNORECASE).strip()

            if display_name and display_name.lower() not in ("steam", "steam community", "") \
                    and "::" not in display_name and "error" not in display_name.lower():
                findings.append(Finding(
                    kind="account", source="steam_gaming_intel",
                    title=f"Steam: @{handle} → {display_name}",
                    url=profile_url,
                    snippet=f"Steam display name={display_name}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "steam", "value": handle, "display_name": display_name},
                ))

                if display_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="steam_gaming_intel",
                        title=f"Steam display name: {display_name}",
                        url=profile_url,
                        snippet=f"Steam og:title display name: {display_name}",
                        evidence="page_check", tier=1,
                        data={"class": "name", "value": display_name},
                    ))

            # Location: appears in profile_in_game_name or profile_location div
            loc_m = re.search(r'class="profile_location[^"]*"[^>]*>([^<]+)', html, re.IGNORECASE)
            if not loc_m:
                loc_m = re.search(r'<span[^>]+class="[^"]*country[^"]*"[^>]*>([^<]+)', html, re.IGNORECASE)
            if loc_m:
                location = loc_m.group(1).strip()
                if location and len(location) > 1:
                    findings.append(Finding(
                        kind="identity", source="steam_gaming_intel",
                        title=f"Steam location: {location}",
                        url=profile_url,
                        snippet=f"Steam profile location={location}",
                        evidence="page_check", tier=2,
                        data={"class": "geo", "value": location},
                    ))

            # Game count
            games_m = re.search(r'(\d+)\s+games?\s+owned', html, re.IGNORECASE)
            if not games_m:
                games_m = re.search(r'(\d+)\s+Games', html)
            if games_m:
                game_count = games_m.group(1)
                findings.append(Finding(
                    kind="signal", source="steam_gaming_intel",
                    title=f"Steam games owned: {game_count}",
                    url=profile_url,
                    snippet=f"Steam games owned={game_count}",
                    evidence="page_check", tier=3,
                    data={"class": "metric", "value": f"games={game_count}"},
                ))
    except Exception:
        pass

    # 2. Steam profile search fallback
    if not findings:
        try:
            search_url = f"https://steamcommunity.com/search/users/#text={handle}"
            resp2 = await client.get(
                search_url,
                headers={"User-Agent": _UA},
            )
            if resp2.status_code == 200 and handle.lower() in resp2.text.lower():
                findings.append(Finding(
                    kind="account", source="steam_gaming_intel",
                    title=f"Steam: found in search for @{handle}",
                    url=f"https://steamcommunity.com/id/{handle}/",
                    snippet=f"Steam user search matched: {handle}",
                    evidence="page_check", tier=3,
                    data={"class": "account", "platform": "steam", "value": handle},
                ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"steam_gaming_intel: no public profile for @{handle}")
    return ModuleResult(findings=findings)
