"""Spotify public profile OSINT — real name and playlist/follower counts.

Spotify open.spotify.com serves og:title and og:description without auth.
The og:title pattern is "Spotify - {Display Name}" for user profiles.
The og:description often contains playlist count and follower count.
The public users API endpoint at api.spotify.com/v1/users/{id} also returns
JSON with display_name and follower count with no key for public profiles.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"


async def spotify_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Spotify user profile: display name, follower count, playlist count."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="spotify_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. Spotify open page (og:title / og:description)
    try:
        resp = await client.get(
            f"https://open.spotify.com/user/{handle}",
            headers={"User-Agent": _UA, "Accept-Language": "en-US,en;q=0.9"},
        )
        if resp.status_code == 200:
            html = resp.text
            profile_url = f"https://open.spotify.com/user/{handle}"

            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc = desc_m.group(1).strip() if desc_m else ""

            # Pattern: "Spotify - {Name}"
            name = ""
            if og_title:
                name_m = re.match(r"^Spotify\s*[-–]\s*(.+)$", og_title, re.IGNORECASE)
                if name_m:
                    name = name_m.group(1).strip()
                elif "spotify" not in og_title.lower():
                    name = og_title

            if name and len(name) > 1:
                findings.append(Finding(
                    kind="account", source="spotify_deep_intel",
                    title=f"Spotify: @{handle} → {name}",
                    url=profile_url,
                    snippet=f"Spotify display name={name}" + (f" desc={og_desc[:80]}" if og_desc else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "spotify", "value": handle, "display_name": name},
                ))

                if name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="spotify_deep_intel",
                        title=f"Spotify display name: {name}",
                        url=profile_url,
                        snippet=f"Spotify og:title display name: {name}",
                        evidence="page_check", tier=1,
                        data={"class": "name", "value": name},
                    ))

            # Parse follower/playlist counts from og:description
            if og_desc:
                followers_m = re.search(r'(\d[\d,]*)\s+followers?', og_desc, re.IGNORECASE)
                playlists_m = re.search(r'(\d[\d,]*)\s+public\s+playlists?', og_desc, re.IGNORECASE)
                if followers_m or playlists_m:
                    snippet_parts = []
                    if followers_m:
                        snippet_parts.append(f"followers={followers_m.group(1)}")
                    if playlists_m:
                        snippet_parts.append(f"playlists={playlists_m.group(1)}")
                    findings.append(Finding(
                        kind="signal", source="spotify_deep_intel",
                        title=f"Spotify stats: {', '.join(snippet_parts)}",
                        url=profile_url,
                        snippet=og_desc[:150],
                        evidence="page_check", tier=3,
                        data={"class": "metric", "value": og_desc[:200]},
                    ))
    except Exception:
        pass

    # 2. Spotify public users API (keyless for public profiles)
    try:
        api_data = await client.get_json(
            f"https://api.spotify.com/v1/users/{handle}",
            headers={"User-Agent": _UA},
        )
        if isinstance(api_data, dict) and api_data.get("id"):
            display_name = api_data.get("display_name") or ""
            followers_obj = api_data.get("followers") or {}
            followers_count = followers_obj.get("total") or 0
            external_urls = api_data.get("external_urls") or {}
            spotify_url = external_urls.get("spotify") or f"https://open.spotify.com/user/{handle}"

            if display_name and display_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="spotify_deep_intel",
                    title=f"Spotify API display_name: {display_name}",
                    url=spotify_url,
                    snippet=f"Spotify API: display_name={display_name} followers={followers_count}",
                    evidence="api_keyless", tier=1,
                    data={"class": "name", "value": display_name, "followers": followers_count},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"spotify_deep_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
