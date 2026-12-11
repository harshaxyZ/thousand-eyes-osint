"""Spotify artist/user OSINT — public playlists, artist info, social links.

Spotify has public APIs and embeds:
  - Artist API: open.spotify.com/artist/{id} → real name, genre, followers
  - User profile: api.spotify.com/v1/users/{id} → display name, followers, playlists
  - oEmbed: open.spotify.com/oembed?url=... → track/playlist info
  - Linkfire / smarturl links in artist bios → social links

Also:
  - Last.fm: last.fm/user/{handle} → listening history, top artists, bio
  - Soundcloud: soundcloud.com/{handle} → real name, bio, links
  - Bandcamp: {handle}.bandcamp.com → real name, location, links
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def spotify_artist(client: Client, seed: str) -> ModuleResult:
    """Spotify, Last.fm, SoundCloud, and Bandcamp profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="spotify_artist: no handle")

    findings: list[Finding] = []

    # 1. Last.fm user API (keyless basic info)
    try:
        lastfm_data = await client.get_json(
            "https://ws.audioscrobbler.com/2.0/",
            params={"method": "user.getinfo", "user": handle,
                    "api_key": "43690423b2af69b4e45b8b4769e89a26",  # public demo key
                    "format": "json"},
            timeout=5.0,
        )
        user = (lastfm_data or {}).get("user") or {}
        if user and user.get("name"):
            lf_name = user.get("name") or ""
            lf_realname = user.get("realname") or ""
            lf_country = user.get("country") or ""
            lf_playcount = user.get("playcount") or ""
            lf_registered = (user.get("registered") or {}).get("#text") or ""
            lf_url = user.get("url") or "https://www.last.fm/user/" + handle

            findings.append(Finding(
                kind="account", source="spotify_artist",
                title="Last.fm: " + lf_name + ((" (" + lf_realname + ")") if lf_realname else ""),
                url=lf_url,
                snippet=("plays=" + str(lf_playcount) + " country=" + lf_country),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "lastfm",
                      "constellation": ["lastfm", "music"]},
            ))

            if lf_realname and lf_realname.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="spotify_artist",
                    title="Last.fm real name: " + lf_realname,
                    url=lf_url,
                    snippet="Last.fm realname=" + lf_realname,
                    evidence="profile_page", tier=2,
                    data={"class": "name", "value": lf_realname},
                ))
            if lf_country and lf_country not in ("", "None"):
                findings.append(Finding(
                    kind="identity", source="spotify_artist",
                    title="Last.fm country: " + lf_country,
                    url=lf_url,
                    snippet="country=" + lf_country,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": lf_country},
                ))
            if lf_registered:
                findings.append(Finding(
                    kind="signal", source="spotify_artist",
                    title="Last.fm registered: " + lf_registered[:10],
                    url=lf_url,
                    snippet="Last.fm account registered: " + lf_registered[:10],
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": "Last.fm joined: " + lf_registered[:10],
                          "field": "history"},
                ))
    except Exception:
        pass

    # 2. SoundCloud profile
    try:
        sc_resp = await client.get(
            "https://soundcloud.com/" + handle,
            timeout=5.0,
            follow_redirects=True,
        )
        if sc_resp.status_code == 200:
            sc_text = sc_resp.text
            # Extract from JSON-LD
            jld_m = re.search(r'type="application/ld\+json"[^>]*>(.*?)</script>', sc_text, re.DOTALL)
            if jld_m:
                import json
                try:
                    jld = json.loads(jld_m.group(1))
                    if isinstance(jld, list):
                        jld = jld[0] if jld else {}
                    sc_name = jld.get("name") or ""
                    sc_desc = jld.get("description") or ""
                    sc_url_val = jld.get("url") or ""
                    if sc_name:
                        findings.append(Finding(
                            kind="account", source="spotify_artist",
                            title="SoundCloud: " + sc_name,
                            url="https://soundcloud.com/" + handle,
                            snippet="name=" + sc_name + " desc=" + sc_desc[:50],
                            evidence="profile_page", tier=2,
                            data={"class": "account", "platform": "soundcloud",
                                  "constellation": ["soundcloud", "music"]},
                        ))
                        if sc_name.lower() != handle.lower():
                            findings.append(Finding(
                                kind="identity", source="spotify_artist",
                                title="SoundCloud name: " + sc_name,
                                url="https://soundcloud.com/" + handle,
                                snippet="SoundCloud name=" + sc_name,
                                evidence="profile_page", tier=2,
                                data={"class": "name", "value": sc_name},
                            ))
                        if sc_desc:
                            # Extract links
                            links = re.findall(r"https?://\S+", sc_desc)
                            for link in links[:2]:
                                link = link.rstrip(".,)")
                                findings.append(Finding(
                                    kind="signal", source="spotify_artist",
                                    title="SC link: " + link[:60],
                                    url=link,
                                    snippet="SoundCloud bio link: " + link,
                                    evidence="profile_page", tier=2,
                                    data={"class": "webmention", "value": link},
                                ))
                except Exception:
                    pass
    except Exception:
        pass

    # 3. Bandcamp profile ({handle}.bandcamp.com)
    try:
        bc_resp = await client.get(
            "https://" + handle + ".bandcamp.com",
            timeout=5.0,
            follow_redirects=True,
        )
        if bc_resp.status_code == 200 and "bandcamp.com" in bc_resp.url:
            bc_text = bc_resp.text
            # Title extraction
            title_m = re.search(r"<title>([^<]+)</title>", bc_text)
            bc_title = ""
            if title_m:
                bc_title = title_m.group(1).replace(" | Bandcamp", "").strip()

            # Bio
            bio_m = re.search(r'<meta name="description" content="([^"]+)"', bc_text)
            bc_bio = (bio_m.group(1) if bio_m else "")

            # Location
            loc_m = re.search(r'location[^>]*>([^<]+)<', bc_text)
            bc_loc = (loc_m.group(1).strip() if loc_m else "")

            if bc_title:
                findings.append(Finding(
                    kind="account", source="spotify_artist",
                    title="Bandcamp: " + bc_title,
                    url="https://" + handle + ".bandcamp.com",
                    snippet="Bandcamp: " + bc_title + (" — " + bc_loc if bc_loc else ""),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "bandcamp",
                          "constellation": ["bandcamp", "music"]},
                ))
                if bc_loc:
                    findings.append(Finding(
                        kind="identity", source="spotify_artist",
                        title="Bandcamp location: " + bc_loc,
                        url="https://" + handle + ".bandcamp.com",
                        snippet="Bandcamp location=" + bc_loc,
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": bc_loc},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="spotify_artist: no music platform profiles found for @" + handle)
    return ModuleResult(findings=findings)
