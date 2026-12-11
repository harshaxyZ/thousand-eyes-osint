"""Music deep intelligence — Spotify artist, Apple Music, SoundCloud, Bandcamp.

Musicians and music fans leave rich trails across audio platforms:

  1. Spotify artist search (keyless with client_credentials but skip):
     Keyless HTML scrape:
     GET https://open.spotify.com/artist/{id}
     og:title: "{Name} on Spotify"
     og:description: "Artists..."
     The ID in the URL = Spotify artist ID

     But: Spotify USER profile:
     GET https://open.spotify.com/user/{handle}
     og:title: "{Name}'s profile | Spotify"

  2. SoundCloud (keyless):
     GET https://api.soundcloud.com/users/{handle} → needs key
     But HTML:
     GET https://soundcloud.com/{handle}
     og:title: "{Name} - Listen on SoundCloud"
     og:description: "Profile with tracks, followers"

  3. Bandcamp:
     GET https://{handle}.bandcamp.com/
     og:title: "{Name} | Bandcamp"
     Reveals: location, links to social media!
     Also: GET https://bandcamp.com/{handle}

  4. Last.fm (keyless!):
     GET https://www.last.fm/user/{handle}
     og:title: "{Name}'s profile | Last.fm"
     API (keyless count):
     GET https://ws.audioscrobbler.com/2.0/?method=user.getinfo&user={handle}&api_key=...
     Requires API key but HTML is rich

  5. Apple Music artist:
     GET https://music.apple.com/us/artist/{handle}
     Usually requires numeric ID

  6. Genius (lyrics/music):
     GET https://genius.com/{handle}
     og:title: "{Name} - Genius"
     Often contains real name, links

  7. Mixcloud (DJs and podcasters):
     GET https://www.mixcloud.com/{handle}/
     og:title: "{Name} on Mixcloud"
     Shows: show count, followers, real name sometimes

  8. YouTube Music profile (covered by youtube_deep)

  9. Audiomack (hip-hop focus):
     GET https://audiomack.com/{handle}
     og:title: "{Name} on Audiomack"

  10. Hypeddit (DJs):
      GET https://hypeddit.com/track/{handle}

  11. SoundCloud user API (via noembed):
      GET https://soundcloud.com/oembed?format=json&url=https://soundcloud.com/{handle}
      Returns: author_name, author_url — KEYLESS!

  12. Rate Your Music:
      GET https://rateyourmusic.com/~{handle}
      og:title: "Profile for {Name}"
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def music_deep(client: Client, seed: str) -> ModuleResult:
    """Music deep intel: SoundCloud oEmbed, Last.fm, Bandcamp, Mixcloud."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_deep: no handle")

    findings: list[Finding] = []

    # 1. SoundCloud via oEmbed (keyless!)
    try:
        sc_data = await client.get_json(
            "https://soundcloud.com/oembed",
            params={
                "format": "json",
                "url": "https://soundcloud.com/" + handle,
            },
        )
        if isinstance(sc_data, dict) and sc_data.get("author_name"):
            sc_name = sc_data["author_name"]
            sc_url = sc_data.get("author_url") or ("https://soundcloud.com/" + handle)

            findings.append(Finding(
                kind="account", source="music_deep",
                title="SoundCloud: " + sc_name,
                url=sc_url,
                snippet="SoundCloud oEmbed: author=" + sc_name,
                evidence="api_check", tier=1,
                data={"class": "account", "platform": "soundcloud"},
            ))

            if sc_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="music_deep",
                    title="SoundCloud real name: " + sc_name,
                    url=sc_url,
                    snippet="SoundCloud: name=" + sc_name,
                    evidence="api_check", tier=1,
                    data={"class": "name", "value": sc_name},
                ))
    except Exception:
        pass

    # 2. Last.fm profile
    try:
        lfm_resp = await client.get(
            "https://www.last.fm/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lfm_resp.status_code == 200:
            html = lfm_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            # Last.fm often has real name in page title
            real_name_m = re.search(r'"realname"\s*:\s*"([^"]{2,60})"', html)
            scrobbles_m = re.search(r'(\d[\d,]+)\s*scrobbles?', html, re.I)

            if og_title_m and "last.fm" in html[:500]:
                lfm_name = og_title_m.group(1).strip()
                real_name = real_name_m.group(1).strip() if real_name_m else ""
                scrobbles = scrobbles_m.group(1).replace(",", "") if scrobbles_m else ""

                findings.append(Finding(
                    kind="account", source="music_deep",
                    title="Last.fm: @" + handle
                          + (" (" + real_name + ")" if real_name else "")
                          + (" | " + scrobbles + " scrobbles" if scrobbles else ""),
                    url="https://www.last.fm/user/" + handle,
                    snippet="Last.fm: name=" + lfm_name + " realname=" + real_name,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "lastfm"},
                ))

                if real_name and real_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="music_deep",
                        title="Last.fm real name: " + real_name,
                        url="https://www.last.fm/user/" + handle,
                        snippet="Last.fm realname=" + real_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": real_name},
                    ))
    except Exception:
        pass

    # 3. Bandcamp profile
    try:
        bc_resp = await client.get(
            "https://bandcamp.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bc_resp.status_code == 200:
            html = bc_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{2,80})"', html)
            if og_title_m and "bandcamp" not in og_title_m.group(1).lower():
                bc_title = og_title_m.group(1).strip()
                name_m = re.match(r'^([^|]+?)(?:\s*\|)', bc_title)
                bc_name = name_m.group(1).strip() if name_m else bc_title

                findings.append(Finding(
                    kind="account", source="music_deep",
                    title="Bandcamp: " + bc_name,
                    url="https://bandcamp.com/" + handle,
                    snippet="Bandcamp: " + bc_title[:80],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "bandcamp"},
                ))
    except Exception:
        pass

    # 4. Mixcloud
    try:
        mc_resp = await client.get(
            "https://www.mixcloud.com/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mc_resp.status_code == 200:
            html = mc_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{2,80})"', html)
            if og_title_m and "mixcloud" not in og_title_m.group(1).lower()[:8]:
                mc_title = og_title_m.group(1).strip()
                name_m = re.match(r'^([^|on]+?)(?:\s+on\s+Mixcloud|\s*\|)', mc_title, re.I)
                mc_name = name_m.group(1).strip() if name_m else mc_title

                if mc_name and len(mc_name) > 2:
                    findings.append(Finding(
                        kind="account", source="music_deep",
                        title="Mixcloud: " + mc_name,
                        url="https://www.mixcloud.com/" + handle + "/",
                        snippet="Mixcloud: " + mc_title[:80],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "mixcloud"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="music_deep: no music profiles for: " + handle)
    return ModuleResult(findings=findings)
