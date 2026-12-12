"""Music streaming intelligence — Spotify, SoundCloud, Last.fm deep.

Musicians and DJs often use real names on music platforms.

Sources:
  1. Spotify artist profile (keyless!):
     GET https://open.spotify.com/artist/{id}
     og:title: "{Artist Name} - Spotify" ← artist name
     But finding the artist ID from handle is tricky

     Spotify artist search (keyless!):
     GET https://api.spotify.com/v1/search?q={handle}&type=user (requires auth)

     Alternative:
     GET https://open.spotify.com/user/{handle}
     og:title: "{Full Name}" if profile is public

  2. SoundCloud (keyless!):
     GET https://soundcloud.com/{handle}
     og:title: "{Full Name} - Hear the world's sounds" ← REAL NAME!
     og:description: follower count + track count

     SoundCloud API v2 (keyless! — no API key needed for public data!):
     GET https://api-v2.soundcloud.com/users?q={handle}&limit=1
     Returns: { collection: [{ full_name, username, followers_count, city, country_code, description }] }

     Direct profile lookup:
     GET https://api-v2.soundcloud.com/resolve?url=https://soundcloud.com/{handle}
     Returns: { kind, id, username, full_name, followers_count, city, country_code }
     This is THE richest endpoint — full name + city + country!

  3. Last.fm (keyless!):
     GET https://ws.audioscrobbler.com/2.0/?method=user.getInfo&user={handle}&api_key=...&format=json
     Requires API key but free to get

     Keyless alternative:
     GET https://www.last.fm/user/{handle}
     og:title: "{handle} – Last.fm" (usually no real name)

  4. Bandcamp (keyless!):
     GET https://{handle}.bandcamp.com
     og:title: has artist name
     But subdomain-based, need handle

  5. Mixcloud (keyless! — already in music_platform_intel.py):
     Already covered via Mixcloud API

  6. Audiomack (keyless!):
     GET https://audiomack.com/{handle}
     og:title: "{Full Name} | Stream and Download Music Free on Audiomack"

STRATEGY: SoundCloud v2 API resolve endpoint gives full_name + city + country (keyless!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def music_streaming_intel(client: Client, seed: str) -> ModuleResult:
    """Music streaming intel: SoundCloud v2 API (full_name + city + country!), Audiomack."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_streaming_intel: no handle")

    findings: list[Finding] = []

    # 1. SoundCloud API v2 resolve (keyless! — full_name + city + country!)
    try:
        sc_data = await client.get_json(
            "https://api-v2.soundcloud.com/resolve",
            params={"url": "https://soundcloud.com/" + handle,
                    "client_id": "iZIs9mchVcX5lhVRyQGGAYlNPVldzAoX"},  # Public client ID
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(sc_data, dict) and sc_data.get("kind") == "user":
            sc_name = sc_data.get("full_name") or ""
            sc_username = sc_data.get("username") or ""
            sc_city = sc_data.get("city") or ""
            sc_country = sc_data.get("country_code") or ""
            sc_followers = sc_data.get("followers_count") or 0
            sc_bio = sc_data.get("description") or ""
            sc_website = sc_data.get("website_url") or ""

            if sc_name or sc_username:
                name_to_show = sc_name or sc_username
                emit = None
                if sc_website:
                    domain_m = re.search(r'https?://([^/?#]+)', sc_website)
                    if domain_m:
                        emit = {"kind": "domain", "value": domain_m.group(1)}

                findings.append(Finding(
                    kind="identity" if sc_name else "signal",
                    source="music_streaming_intel",
                    title="SoundCloud: @" + handle + " → " + name_to_show
                          + (" (" + sc_city + ")" if sc_city else "")
                          + (" " + str(sc_followers) + " followers" if sc_followers else ""),
                    url="https://soundcloud.com/" + handle,
                    snippet="SoundCloud: handle=" + handle
                            + " full_name=" + (sc_name or "?")
                            + (" city=" + sc_city if sc_city else "")
                            + (" country=" + sc_country if sc_country else "")
                            + (" followers=" + str(sc_followers) if sc_followers else "")
                            + (" website=" + sc_website[:30] if sc_website else ""),
                    evidence="api_check", tier=1 if sc_name else 2,
                    data={"class": "identity" if sc_name else "account",
                          "platform": "soundcloud",
                          "value": handle,
                          "real_name": sc_name,
                          "city": sc_city,
                          "country": sc_country},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 2. Audiomack (keyless!)
    try:
        am_resp = await client.get(
            "https://audiomack.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if am_resp.status_code == 200:
            html = am_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            am_name = re.sub(r'\s*\|.*$', '', og_title).strip()

            if am_name and am_name.lower() != handle.lower() and "audiomack" not in am_name.lower():
                findings.append(Finding(
                    kind="identity", source="music_streaming_intel",
                    title="Audiomack: @" + handle + " → " + am_name,
                    url="https://audiomack.com/" + handle,
                    snippet="Audiomack: handle=" + handle + " name=" + am_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "audiomack",
                          "value": handle,
                          "real_name": am_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="music_streaming_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
