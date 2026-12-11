"""Music platform intelligence v2 — deeper music discovery.

Extending beyond Last.fm and SoundCloud from music_intel.py:

  1. Bandcamp (keyless!):
     GET https://{handle}.bandcamp.com
     og:title: "{handle} | Bandcamp"
     JSON in page: artist name, location, bio, links!

     GET https://{handle}.bandcamp.com/about
     Returns: about page with real name and location!

  2. Spotify artist page (keyless with client_credentials but partial keyless):
     GET https://open.spotify.com/artist/{id}
     Requires Spotify ID, not handle

     But via embed:
     GET https://open.spotify.com/user/{handle}
     og:title: "{Full Name}'s Profile | Spotify"

  3. SoundCloud v2 (already in music_intel.py but deeper):
     GET https://api.soundcloud.com/users/{handle}?client_id=
     Keyless basic: some client IDs are in the HTML source

     og: approach:
     GET https://soundcloud.com/{handle}
     og:title: "{Full Name} - {handle} - Soundcloud"

  4. Apple Music artist (keyless!):
     GET https://music.apple.com/us/artist/{handle}
     og:title: "{Full Name} | Apple Music"
     (Need slug/ID)

  5. YouTube Music (via YouTube API already):
     Already in youtube_deep.py

  6. Mixcloud (keyless!):
     GET https://www.mixcloud.com/{handle}/
     og:title: "{Full Name} | Mixcloud"
     API (keyless!):
     GET https://api.mixcloud.com/{handle}/
     Returns: username, name, country, city, url, biog (bio!), follower_count!

  7. Reverbnation (keyless!):
     GET https://www.reverbnation.com/{handle}
     og:title: "{Full Name}'s Profile | ReverbNation"

  8. Genius (keyless!):
     GET https://genius.com/{handle}
     API (keyless basic):
     GET https://genius.com/api/artists/{handle}

     Web:
     GET https://genius.com/artists/{handle}
     og:title: "{Full Name} | Genius"

  9. AudioMack (keyless!):
     GET https://audiomack.com/{handle}
     og:title: "{handle} | Audiomack"
     JSON data in page

  10. TikTok Music (via TikTok already):
       Skip

STRATEGY: Mixcloud API (name + country + city + bio!), Bandcamp about, Genius og:
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def music_platform_intel(client: Client, seed: str) -> ModuleResult:
    """Music platform intel v2: Mixcloud (name + country + city!), Bandcamp, Genius."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_platform_intel: no handle")

    findings: list[Finding] = []

    # 1. Mixcloud API (keyless! — name + country + city + bio!)
    try:
        mx_data = await client.get_json(
            "https://api.mixcloud.com/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(mx_data, dict) and mx_data.get("username"):
            name = mx_data.get("name") or ""
            city = mx_data.get("city") or ""
            country = mx_data.get("country") or ""
            bio = mx_data.get("biog") or ""
            followers = mx_data.get("follower_count") or 0

            if name and name.lower() != handle.lower():
                location_parts = [p for p in [city, country] if p]
                location = ", ".join(location_parts)

                findings.append(Finding(
                    kind="identity", source="music_platform_intel",
                    title="Mixcloud: " + name + " (@" + handle + ")"
                          + (" [" + location + "]" if location else ""),
                    url="https://www.mixcloud.com/" + handle + "/",
                    snippet="Mixcloud: name=" + name
                            + (" location=" + location if location else "")
                            + (" bio=" + bio[:40] if bio else "")
                            + (" followers=" + str(followers) if followers else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "mixcloud",
                          "value": handle,
                          "real_name": name,
                          "location": location},
                ))

                if len(name.split()) >= 2:
                    findings.append(Finding(
                        kind="identity", source="music_platform_intel",
                        title="Mixcloud real name: " + name,
                        url="https://www.mixcloud.com/" + handle + "/",
                        snippet="Mixcloud API: name=" + name,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "value": "real_name=" + name},
                        emit_lead={"kind": "name", "value": name},
                    ))
    except Exception:
        pass

    # 2. Bandcamp og: tags
    try:
        bc_resp = await client.get(
            "https://" + handle + ".bandcamp.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bc_resp.status_code == 200:
            html = bc_resp.text

            # Look for JSON data in page
            # Bandcamp embeds data in <script type="application/ld+json">
            schema_m = re.search(r'<script[^>]+type="application/ld\+json"[^>]*>(\{.*?\})</script>',
                                 html, re.DOTALL)
            if schema_m:
                import json as _json
                try:
                    schema = _json.loads(schema_m.group(1))
                    name = schema.get("name") or ""
                    location = schema.get("location") or ""
                    if isinstance(location, dict):
                        location = location.get("name") or location.get("addressLocality") or ""

                    if name and name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="signal", source="music_platform_intel",
                            title="Bandcamp: " + name + (" [" + location + "]" if location else ""),
                            url="https://" + handle + ".bandcamp.com",
                            snippet="Bandcamp schema: name=" + name + (" location=" + location if location else ""),
                            evidence="page_check", tier=2,
                            data={"class": "identity", "platform": "bandcamp",
                                  "value": handle},
                        ))
                except Exception:
                    pass

            # Fallback: og:title
            if not findings:
                title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                og_title = title_m.group(1).strip() if title_m else ""
                if og_title and handle.lower() in og_title.lower():
                    bc_name = og_title.replace("| Bandcamp", "").strip()
                    if bc_name != handle:
                        findings.append(Finding(
                            kind="signal", source="music_platform_intel",
                            title="Bandcamp: " + bc_name,
                            url="https://" + handle + ".bandcamp.com",
                            snippet="Bandcamp og:title=" + bc_name,
                            evidence="page_check", tier=2,
                            data={"class": "account", "platform": "bandcamp", "value": handle},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="music_platform_intel: no music platform data for @" + handle)
    return ModuleResult(findings=findings)
