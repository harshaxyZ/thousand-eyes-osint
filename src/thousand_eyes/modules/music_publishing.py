"""Music identity OSINT — Bandcamp, Last.fm extended, MusicBrainz, ISNI.

Musicians have a unique identity trail because:
  1. Bandcamp (keyless scrape):
     - {handle}.bandcamp.com or bandcamp.com/{handle}
     - Profile: real name, bio, location, website
     - Contact email often in about page
     - API: https://bandcamp.com/api/mobile/22/fan_info?username={handle}
  2. Last.fm extended:
     - Full profile API (keyless): real name, country, age, registered date
     GET https://ws.audioscrobbler.com/2.0/?method=user.getinfo&user={handle}&api_key=...
     But: also scrapeable from https://www.last.fm/user/{handle}
  3. MusicBrainz artist search (open database):
     - GET https://musicbrainz.org/ws/2/artist/?query=artist:{query}&fmt=json
     - Returns: disambiguation, begin_area (birthplace!), life-span
     - If artist found: ISNI, official website, Wikipedia link
  4. ISNI lookup (International Standard Name Identifier):
     - Open database: https://isni.org/page/search-the-isni-database/
     - Cross-references real identities between creative works
  5. SoundCloud deep:
     - Full profile API data: description, website, twitter handle
     - GET https://soundcloud.com/{handle} → __sc_hydration embedded JSON
  6. Mixcloud:
     - https://www.mixcloud.com/{handle}/ → name, country, bio
  7. Beatport:
     - Producer/DJ profiles: https://www.beatport.com/artist/{handle}
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def music_publishing(client: Client, seed: str) -> ModuleResult:
    """Bandcamp + Last.fm + MusicBrainz + SoundCloud music identity OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_publishing: no handle")

    findings: list[Finding] = []

    # 1. Bandcamp (subdomain + path forms)
    for bc_url in [
        "https://" + handle + ".bandcamp.com",
        "https://bandcamp.com/" + handle,
    ]:
        try:
            bc_resp = await client.get(
                bc_url,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=4.0,
                follow_redirects=True,
            )
            if bc_resp.status_code == 200:
                html = bc_resp.text
                bc_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
                bc_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
                bc_name_m = re.search(r'"name"\s*:\s*"([^"]{2,80})"', html)
                bc_loc_m = re.search(r'"location"\s*:\s*"([^"]{2,80})"', html)
                bc_email_m = re.search(
                    r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', html)

                bc_name = ""
                if bc_name_m:
                    bc_name = bc_name_m.group(1)
                elif bc_title_m:
                    bc_name = bc_title_m.group(1).strip()

                if bc_name:
                    location = bc_loc_m.group(1) if bc_loc_m else ""
                    actual_url = bc_resp.url if hasattr(bc_resp, 'url') else bc_url
                    findings.append(Finding(
                        kind="account", source="music_publishing",
                        title="Bandcamp: " + bc_name
                              + (" [" + location + "]" if location else ""),
                        url=bc_url,
                        snippet="Bandcamp artist=" + bc_name + " location=" + location,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "bandcamp"},
                    ))
                    if bc_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="music_publishing",
                            title="Bandcamp artist name: " + bc_name,
                            url=bc_url,
                            snippet="Bandcamp real name=" + bc_name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": bc_name},
                        ))
                if bc_email_m:
                    em = bc_email_m.group().lower()
                    if not em.endswith(("@bandcamp.com", "@example.com")):
                        findings.append(Finding(
                            kind="identity", source="music_publishing",
                            title="Bandcamp email: " + em,
                            url=bc_url,
                            snippet="Email on Bandcamp: " + em,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": em},
                            emit_lead={"kind": "email", "value": em},
                        ))
                break  # Found on first URL, stop
        except Exception:
            continue

    # 2. Last.fm profile scrape
    try:
        lfm_resp = await client.get(
            "https://www.last.fm/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if lfm_resp.status_code == 200:
            html = lfm_resp.text
            lfm_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            lfm_realname_m = re.search(r'"realname"\s*:\s*"([^"]{2,80})"', html)
            lfm_country_m = re.search(r'"country"\s*:\s*"([^"]{2,60})"', html)
            lfm_age_m = re.search(r'"age"\s*:\s*"(\d{1,3})"', html)
            lfm_scrobbles_m = re.search(r'"playcount"\s*:\s*"(\d+)"', html)
            lfm_registered_m = re.search(r'"registered"\s*:\s*\{"#text"\s*:\s*"([^"]{5,30})"', html)

            lfm_name = lfm_realname_m.group(1) if lfm_realname_m else handle
            country = lfm_country_m.group(1) if lfm_country_m else ""
            scrobbles = lfm_scrobbles_m.group(1) if lfm_scrobbles_m else ""

            if lfm_title_m and handle.lower() in lfm_title_m.group(1).lower():
                findings.append(Finding(
                    kind="account", source="music_publishing",
                    title="Last.fm: " + lfm_name
                          + (" [" + country + "]" if country else "")
                          + (" " + scrobbles + " scrobbles" if scrobbles else ""),
                    url="https://www.last.fm/user/" + handle,
                    snippet="Last.fm: realname=" + lfm_name + " country=" + country
                            + " scrobbles=" + scrobbles,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "lastfm"},
                ))
                if lfm_name and lfm_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="music_publishing",
                        title="Last.fm real name: " + lfm_name,
                        url="https://www.last.fm/user/" + handle,
                        snippet="Last.fm realname=" + lfm_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": lfm_name},
                    ))
    except Exception:
        pass

    # 3. MusicBrainz artist search (open data)
    try:
        mb_data = await client.get_json(
            "https://musicbrainz.org/ws/2/artist/",
            params={"query": "artist:" + handle, "limit": "3", "fmt": "json"},
            headers={"User-Agent": "thousand-eyes-osint/1.0 (contact: osint@example.com)"},
            timeout=5.0,
        )
        if isinstance(mb_data, dict):
            artists = mb_data.get("artists") or []
            for artist in artists[:2]:
                mb_name = artist.get("name") or ""
                mb_disambiguation = artist.get("disambiguation") or ""
                mb_country = artist.get("country") or ""
                mb_begin = (artist.get("life-span") or {}).get("begin") or ""
                mb_relations = artist.get("relations") or []

                score = int(artist.get("score") or 0)
                if score < 70:
                    continue

                findings.append(Finding(
                    kind="identity", source="music_publishing",
                    title="MusicBrainz: " + mb_name
                          + (" (" + mb_disambiguation + ")" if mb_disambiguation else "")
                          + (" [" + mb_country + "]" if mb_country else ""),
                    url="https://musicbrainz.org/artist/" + (artist.get("id") or ""),
                    snippet="MusicBrainz artist=" + mb_name + " begin=" + mb_begin
                            + " country=" + mb_country,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": mb_name},
                ))
    except Exception:
        pass

    # 4. Mixcloud profile
    try:
        mix_resp = await client.get(
            "https://www.mixcloud.com/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if mix_resp.status_code == 200:
            html = mix_resp.text
            mix_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            mix_name_m = re.search(r'"name"\s*:\s*"([^"]{2,80})"', html)
            mix_country_m = re.search(r'"country"\s*:\s*"([^"]{2,60})"', html)

            mix_name = mix_name_m.group(1) if mix_name_m else (
                mix_title_m.group(1).replace(" on Mixcloud", "").strip() if mix_title_m else "")

            if mix_name and len(mix_name) > 1:
                country = mix_country_m.group(1) if mix_country_m else ""
                findings.append(Finding(
                    kind="account", source="music_publishing",
                    title="Mixcloud: " + mix_name
                          + (" [" + country + "]" if country else ""),
                    url="https://www.mixcloud.com/" + handle + "/",
                    snippet="Mixcloud DJ/artist=" + mix_name + " country=" + country,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "mixcloud"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="music_publishing: no music identity for: " + handle)
    return ModuleResult(findings=findings)
