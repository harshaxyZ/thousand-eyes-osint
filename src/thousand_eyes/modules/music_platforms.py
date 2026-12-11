"""Music platform OSINT — SoundCloud, Bandcamp, Spotify artist.

Extends spotify_artist.py with deeper scraping across all music platforms:
  SoundCloud (open API):
    - full_name, description, city, country_code
    - website_title + website_url (portfolio pivot)
    - followers, tracks count

  Bandcamp (HTML):
    - Band/artist name, bio, location
    - Links to social profiles in bio

  Last.fm (open API):
    - Real name, country, registered date
    - User's tags/genres (listening taste → identity signal)
    - Connected apps (Last.fm shows what apps scrobble)

  Spotify (public API):
    - Artist name, followers, genres
    - Official website, socials from linkfire/artist page
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult

_SC_API = "https://api-v2.soundcloud.com"
# SoundCloud public client_id (embedded in web app)
_SC_CLIENT_ID = "iZIs9mchVcX5lhVRyQGGAYlNPVldzAoX"


async def music_platforms(client: Client, seed: str) -> ModuleResult:
    """SoundCloud, Bandcamp, Last.fm music platform profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_platforms: no handle")

    findings: list[Finding] = []

    # 1. SoundCloud user
    try:
        sc_resolve = await client.get_json(
            _SC_API + "/resolve",
            params={"url": "https://soundcloud.com/" + handle, "client_id": _SC_CLIENT_ID},
            timeout=5.0,
        )
        if isinstance(sc_resolve, dict) and sc_resolve.get("kind") == "user":
            sc_full_name = sc_resolve.get("full_name") or ""
            sc_city = sc_resolve.get("city") or ""
            sc_country = sc_resolve.get("country_code") or ""
            sc_desc = sc_resolve.get("description") or ""
            sc_web_url = sc_resolve.get("website_url") or ""
            sc_web_title = sc_resolve.get("website_title") or ""
            sc_followers = sc_resolve.get("followers_count") or 0
            sc_tracks = sc_resolve.get("track_count") or 0
            sc_permalink = sc_resolve.get("permalink_url") or "https://soundcloud.com/" + handle

            findings.append(Finding(
                kind="account", source="music_platforms",
                title="SoundCloud: " + (sc_full_name or handle),
                url=sc_permalink,
                snippet="full_name=" + sc_full_name + " city=" + sc_city
                        + " followers=" + str(sc_followers),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "soundcloud"},
            ))

            if sc_full_name and sc_full_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="music_platforms",
                    title="SoundCloud name: " + sc_full_name,
                    url=sc_permalink,
                    snippet="SoundCloud full_name=" + sc_full_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": sc_full_name},
                ))

            if sc_city:
                loc = sc_city + (", " + sc_country if sc_country else "")
                findings.append(Finding(
                    kind="identity", source="music_platforms",
                    title="SoundCloud location: " + loc,
                    url=sc_permalink,
                    snippet="location=" + loc,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": loc},
                ))

            if sc_web_url:
                title_str = (" (" + sc_web_title + ")") if sc_web_title else ""
                findings.append(Finding(
                    kind="signal", source="music_platforms",
                    title="SoundCloud website: " + sc_web_url[:60] + title_str[:20],
                    url=sc_web_url,
                    snippet="website=" + sc_web_url + title_str,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": sc_web_url},
                ))
    except Exception:
        pass

    # 2. Bandcamp
    try:
        bc_resp = await client.get(
            "https://" + handle + ".bandcamp.com",
            timeout=5.0,
            follow_redirects=True,
        )
        if bc_resp.status_code == 200:
            html = bc_resp.text
            title_m = re.search(r'<title>([^|<]{3,80})', html)
            meta_desc_m = re.search(r'<meta name="description" content="([^"]{5,300})"', html)
            loc_m = re.search(r'"bio"\s*:\s*"([^"]{5,300})"', html)
            # Location from band_location
            band_loc_m = re.search(r'"band_location"\s*:\s*"([^"]{2,80})"', html)
            # Email from contact info
            em_ms = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', html)

            if title_m:
                bc_name = title_m.group(1).strip()
                if bc_name and bc_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="account", source="music_platforms",
                        title="Bandcamp: " + bc_name,
                        url="https://" + handle + ".bandcamp.com",
                        snippet="Bandcamp artist=" + bc_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "bandcamp"},
                    ))
                    if bc_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="music_platforms",
                            title="Bandcamp name: " + bc_name,
                            url="https://" + handle + ".bandcamp.com",
                            snippet="Bandcamp name=" + bc_name,
                            evidence="profile_page", tier=2,
                            data={"class": "name", "value": bc_name},
                        ))

            if band_loc_m:
                findings.append(Finding(
                    kind="identity", source="music_platforms",
                    title="Bandcamp location: " + band_loc_m.group(1),
                    url="https://" + handle + ".bandcamp.com",
                    snippet="band_location=" + band_loc_m.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": band_loc_m.group(1)},
                ))
    except Exception:
        pass

    # 3. Last.fm user info
    try:
        lf_data = await client.get_json(
            "https://ws.audioscrobbler.com/2.0/",
            params={
                "method": "user.getinfo",
                "user": handle,
                "api_key": "b25b959554ed76058ac220b7b2e0a026",  # public free key
                "format": "json",
            },
            timeout=5.0,
        )
        if isinstance(lf_data, dict) and not lf_data.get("error"):
            user = lf_data.get("user") or {}
            lf_name = user.get("realname") or ""
            lf_country = user.get("country") or ""
            lf_registered = (user.get("registered") or {}).get("#text") or ""
            lf_playcount = user.get("playcount") or ""

            if lf_name or lf_country:
                findings.append(Finding(
                    kind="account", source="music_platforms",
                    title="Last.fm: " + (lf_name or handle),
                    url="https://www.last.fm/user/" + handle,
                    snippet="realname=" + lf_name + " country=" + lf_country,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "lastfm"},
                ))
                if lf_name and lf_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="music_platforms",
                        title="Last.fm real name: " + lf_name,
                        url="https://www.last.fm/user/" + handle,
                        snippet="Last.fm realname=" + lf_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": lf_name},
                    ))
                if lf_country and lf_country not in ("None", "", "0"):
                    findings.append(Finding(
                        kind="identity", source="music_platforms",
                        title="Last.fm country: " + lf_country,
                        url="https://www.last.fm/user/" + handle,
                        snippet="country=" + lf_country,
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": lf_country},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="music_platforms: not found on SoundCloud, Bandcamp, or Last.fm")
    return ModuleResult(findings=findings)
