"""Chess.com and Lichess profile OSINT.

Chess platforms have surprisingly rich public profiles:
  Chess.com API (free, no key):
    - username, name (real name if set), location, country
    - title (GM/IM/FM/CM — signals professional/serious player)
    - followers, league, joined date
    - Linked socials: Twitter, Twitch, YouTube, Facebook
    - Avatar (reverse image search)

  Lichess API (completely open, no key):
    - username, real name, bio, location
    - Flair, patron status (financial signal)
    - Social links in bio
    - Linked accounts: Bluesky, Mastodon handles sometimes in bio

This is valuable because:
  - Chess.com 'name' field shows real name when set
  - 'location' is real (users set it for community)
  - Linked socials are explicitly declared cross-platform links
  - Country code → nationality signal
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def chess_profiles(client: Client, seed: str) -> ModuleResult:
    """Chess.com and Lichess player profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="chess_profiles: no handle")

    findings: list[Finding] = []

    # 1. Chess.com
    try:
        cc_data = await client.get_json(
            "https://api.chess.com/pub/player/" + handle,
            headers={"User-Agent": "OSINT-audit-selfcheck/1.0"},
            timeout=5.0,
        )
        if isinstance(cc_data, dict) and cc_data.get("@id"):
            name = cc_data.get("name") or ""
            username = cc_data.get("username") or handle
            location = cc_data.get("location") or ""
            country_url = cc_data.get("country") or ""  # e.g. "https://api.chess.com/pub/country/US"
            title = cc_data.get("title") or ""  # GM, IM, FM, etc.
            followers = cc_data.get("followers") or 0
            joined = cc_data.get("joined") or 0
            avatar = cc_data.get("avatar") or ""
            # Social links
            twitch = cc_data.get("twitch_url") or ""
            twitter = ""  # sometimes in links

            profile_url = "https://www.chess.com/member/" + username

            findings.append(Finding(
                kind="account", source="chess_profiles",
                title="Chess.com: " + (name or username) + ((" [" + title + "]") if title else ""),
                url=profile_url,
                snippet="name=" + name + " location=" + location + " followers=" + str(followers),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "chessdotcom"},
            ))

            if name and name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="chess_profiles",
                    title="Chess.com name: " + name,
                    url=profile_url,
                    snippet="Chess.com real name=" + name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": name},
                ))

            if location:
                findings.append(Finding(
                    kind="identity", source="chess_profiles",
                    title="Chess.com location: " + location,
                    url=profile_url,
                    snippet="location=" + location,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": location},
                ))

            if country_url:
                country_code = country_url.split("/")[-1]
                findings.append(Finding(
                    kind="signal", source="chess_profiles",
                    title="Chess.com country: " + country_code,
                    url=profile_url,
                    snippet="country=" + country_code,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": "Country: " + country_code},
                ))

            if title:
                findings.append(Finding(
                    kind="signal", source="chess_profiles",
                    title="Chess title: " + title,
                    url=profile_url,
                    snippet="Chess.com title: " + title + " (professional chess player)",
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "Chess " + title, "field": "history"},
                ))

            if twitch:
                tw_handle = twitch.rstrip("/").split("/")[-1]
                findings.append(Finding(
                    kind="signal", source="chess_profiles",
                    title="Chess.com → Twitch: " + tw_handle,
                    url=twitch,
                    snippet="Chess.com explicit Twitch link: " + twitch,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "twitch", "value": tw_handle},
                ))
    except Exception:
        pass

    # 2. Lichess
    try:
        lc_data = await client.get_json(
            "https://lichess.org/api/user/" + handle,
            headers={"Accept": "application/json"},
            timeout=5.0,
        )
        if isinstance(lc_data, dict) and lc_data.get("id"):
            lc_name = (lc_data.get("profile") or {}).get("realName") or ""
            lc_location = (lc_data.get("profile") or {}).get("location") or ""
            lc_bio = (lc_data.get("profile") or {}).get("bio") or ""
            lc_country = (lc_data.get("profile") or {}).get("country") or ""
            lc_title = lc_data.get("title") or ""
            lc_followers = lc_data.get("nbFollowers") or 0
            lc_url = "https://lichess.org/@/" + lc_data.get("username", handle)

            if lc_name or lc_location or lc_bio:
                findings.append(Finding(
                    kind="account", source="chess_profiles",
                    title="Lichess: @" + lc_data.get("username", handle)
                          + ((" [" + lc_title + "]") if lc_title else ""),
                    url=lc_url,
                    snippet="name=" + lc_name + " location=" + lc_location,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "lichess"},
                ))

                if lc_name:
                    findings.append(Finding(
                        kind="identity", source="chess_profiles",
                        title="Lichess name: " + lc_name,
                        url=lc_url,
                        snippet="Lichess real name=" + lc_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": lc_name},
                    ))

                if lc_location:
                    findings.append(Finding(
                        kind="identity", source="chess_profiles",
                        title="Lichess location: " + lc_location,
                        url=lc_url,
                        snippet="location=" + lc_location,
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": lc_location},
                    ))

                if lc_bio:
                    findings.append(Finding(
                        kind="identity", source="chess_profiles",
                        title="Lichess bio: " + lc_bio[:80],
                        url=lc_url,
                        snippet="bio=" + lc_bio[:200],
                        evidence="profile_page", tier=2,
                        data={"class": "bio", "value": lc_bio[:300]},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="chess_profiles: not found on Chess.com or Lichess")
    return ModuleResult(findings=findings)
