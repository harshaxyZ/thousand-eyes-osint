"""FACEIT/gaming intel — FACEIT competitive gaming platform, ESL, HLTV.

Competitive gaming platforms reveal a LOT:
  1. FACEIT (CS:GO, Valorant, etc.):
     GET https://open.faceit.com/data/v4/players?nickname={handle}
     Requires auth key :(

     But keyless alt:
     GET https://www.faceit.com/en/{game}/{handle}
     og:title: "{handle} | FACEIT"
     og:description: "{skill_level}, {ELO} ELO, {matches} matches, {country}"

  2. HLTV (CS:GO):
     GET https://www.hltv.org/search?query={handle}
     Returns: player profiles with real name, country, team

  3. ESL Gaming:
     GET https://play.eslgaming.com/player/{handle}
     Returns: player info

  4. Battlefy:
     GET https://battlefy.com/users/{handle}
     Returns: tournament registrations (real name in some!)

  5. Challonge:
     GET https://challonge.com/users/{handle}.json
     Returns: profile (real name sometimes!)

  6. Chess.com (keyless!):
     GET https://api.chess.com/pub/player/{handle}
     Returns: name, country, joined, followers, online status!

  7. Lichess.org (keyless!):
     GET https://lichess.org/api/user/{handle}
     Returns: username, createdAt, profile (real name!), perfs (chess ratings)
     profile.realName → REAL NAME!
     profile.country → country code!
     profile.location → location!
     profile.bio → bio!

  8. BoardGameArena (BGA):
     GET https://boardgamearena.com/player?id={id}
     (requires ID not handle)

STRATEGY: Chess.com profile (keyless!), Lichess real name (keyless!), FACEIT og: tags
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def faceit_intel(client: Client, seed: str) -> ModuleResult:
    """FACEIT/gaming intel: Chess.com profile (name!), Lichess real name, FACEIT og:."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="faceit_intel: no handle")

    findings: list[Finding] = []

    # 1. Chess.com API (keyless!)
    try:
        chess_data = await client.get_json(
            "https://api.chess.com/pub/player/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(chess_data, dict) and chess_data.get("username"):
            username = chess_data.get("username") or ""
            name = chess_data.get("name") or ""
            location = chess_data.get("location") or ""
            country = chess_data.get("country") or ""
            joined = chess_data.get("joined") or 0
            followers = chess_data.get("followers") or 0

            # Country code from URL: https://api.chess.com/pub/country/US
            country_code = ""
            if country:
                country_code = country.split("/")[-1] if "/" in country else country

            # Format join date
            joined_str = ""
            if joined:
                import datetime
                dt = datetime.datetime.fromtimestamp(float(joined), tz=datetime.timezone.utc)
                joined_str = dt.strftime("%Y-%m-%d")

            title = "Chess.com: @" + username
            if name:
                title += " (" + name + ")"
            if country_code:
                title += " [" + country_code + "]"

            findings.append(Finding(
                kind="account", source="faceit_intel",
                title=title,
                url="https://www.chess.com/member/" + username,
                snippet="Chess.com: username=" + username
                        + (" name=" + name if name else "")
                        + (" location=" + location if location else "")
                        + (" country=" + country_code if country_code else "")
                        + (" joined=" + joined_str if joined_str else "")
                        + (" followers=" + str(followers) if followers else ""),
                evidence="api_check", tier=1,
                data={"class": "account", "platform": "chess.com",
                      "value": username,
                      "real_name": name,
                      "country": country_code,
                      "location": location},
            ))
    except Exception:
        pass

    # 2. Lichess.org API (keyless! — reveals real name!)
    try:
        lichess_data = await client.get_json(
            "https://lichess.org/api/user/" + handle,
            headers={"Accept": "application/json",
                     "User-Agent": "Mozilla/5.0"},
        )
        if isinstance(lichess_data, dict) and lichess_data.get("username"):
            username = lichess_data.get("username") or ""
            profile = lichess_data.get("profile") or {}
            real_name = profile.get("realName") or "" if isinstance(profile, dict) else ""
            country = profile.get("country") or "" if isinstance(profile, dict) else ""
            location = profile.get("location") or "" if isinstance(profile, dict) else ""
            bio = profile.get("bio") or "" if isinstance(profile, dict) else ""
            created_at = lichess_data.get("createdAt") or 0

            # createdAt is in ms
            created_str = ""
            if created_at:
                import datetime
                dt = datetime.datetime.fromtimestamp(float(created_at) / 1000, tz=datetime.timezone.utc)
                created_str = dt.strftime("%Y-%m-%d")

            title = "Lichess: @" + username
            if real_name:
                title += " → " + real_name + " (REAL NAME!)"

            findings.append(Finding(
                kind="identity" if real_name else "account", source="faceit_intel",
                title=title,
                url="https://lichess.org/@/" + username,
                snippet="Lichess: username=" + username
                        + (" real_name=" + real_name if real_name else "")
                        + (" country=" + country if country else "")
                        + (" location=" + location if location else "")
                        + (" joined=" + created_str if created_str else ""),
                evidence="api_check", tier=1,
                data={"class": "account", "platform": "lichess",
                      "value": username,
                      "real_name": real_name,
                      "country": country,
                      "location": location},
            ))

            # Emit real name as a lead
            if real_name and len(real_name.split()) >= 2:
                findings.append(Finding(
                    kind="identity", source="faceit_intel",
                    title="Lichess real name: " + real_name,
                    url="https://lichess.org/@/" + username,
                    snippet="Lichess profile.realName=" + real_name,
                    evidence="api_check", tier=1,
                    data={"class": "identity", "value": "real_name=" + real_name},
                    emit_lead={"kind": "name", "value": real_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="faceit_intel: no gaming data for @" + handle)
    return ModuleResult(findings=findings)
