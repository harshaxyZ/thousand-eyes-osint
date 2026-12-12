"""Sports, gaming, and eSports platform intelligence.

Athletes and gamers leave identity traces across sports tracking platforms.

Sources:
  1. Chess.com (keyless!):
     GET https://api.chess.com/pub/player/{handle}
     Returns: { username, name, country, followers, is_streamer, twitch_url, ... }
     Real name + country!

  2. Lichess.org (keyless!):
     GET https://lichess.org/api/user/{handle}
     Returns: { id, username, title, profile: { realName, country, bio, links } }
     Real name + country!

  3. Battlefy (eSports tournament platform — keyless!):
     GET https://battlefy.com/{handle}

  4. Challonge (tournament brackets — keyless!):
     GET https://challonge.com/{handle}

  5. Toornament (keyless!):
     Tournament platform

  6. Strava (fitness already in fitness_intel.py) — SKIP

  7. Garmin Connect (keyless!):
     GET https://connect.garmin.com/modern/profile/{handle}
     Requires auth

  8. Zwift (keyless!):
     GET https://www.zwift.com/athlete/{id}
     Requires numeric ID

  9. 2048 (simple game) — SKIP

  10. Lichess — real name!

  11. Chess.com — real name!

  12. ESL (eSports league — keyless!):
       GET https://play.eslgaming.com/player/{handle}
       og:title: "{Full Name} - ESL Gaming" ← REAL NAME!
       Shows: game, country, wins

  13. FACEIT (eSports — keyless!):
       GET https://www.faceit.com/en/players/{handle}
       og:title: "{handle} - FACEIT" (not real name usually)
       But: og:description shows game, level, country

  14. HLTV (CS:GO — keyless!):
       GET https://www.hltv.org/player/{id}/{handle}
       Requires numeric ID

  15. OP.GG (League of Legends — keyless!):
       GET https://www.op.gg/summoners/{region}/{handle}
       og:title: "{handle} - Summoner Stats | OP.GG" (not real name)
       But: shows rank, champion mastery

  16. Tracker.gg (keyless! — already in gaming_deep_intel.py for some games) — SKIP

  17. Warcraft Logs (keyless!):
       GET https://www.warcraftlogs.com/character/{region}/{server}/{handle}
       Shows: character stats, real parse data

  18. HoN (Heroes of Newerth — deprecated) — SKIP

  19. Summoner stats aggregators — SKIP

  20. NameMC (Minecraft — keyless!):
       GET https://namemc.com/profile/{handle}
       og:title: "{handle} - NameMC" (not real name)
       But: shows skin, UUID, previous names (identity chaining!)
       Previous names = identity trail!

  21. VLR.gg (Valorant — keyless!):
       GET https://www.vlr.gg/player/{id}/{handle}
       Requires numeric ID

STRATEGY: Chess.com API (keyless! real name + country!), Lichess API (keyless! real name + country!),
          ESL Gaming (real name!), NameMC (Minecraft name history!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def sports_intel(client: Client, seed: str) -> ModuleResult:
    """Sports/gaming intel: Chess.com API (real name!), Lichess API (real name!), ESL Gaming."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="sports_intel: no handle")

    findings: list[Finding] = []

    # 1. Chess.com public API (keyless! — real name + country!)
    try:
        chess_data: Any = await client.get_json(
            "https://api.chess.com/pub/player/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(chess_data, dict) and chess_data.get("username"):
            chess_name = chess_data.get("name") or ""
            chess_country = chess_data.get("country") or ""
            chess_followers = chess_data.get("followers") or 0
            chess_twitch = chess_data.get("twitch_url") or ""
            chess_location = chess_data.get("location") or ""

            # Country is a URL like https://api.chess.com/pub/country/US
            if chess_country:
                country_code = chess_country.rstrip("/").split("/")[-1]
                chess_country = country_code
            else:
                chess_country = ""

            if chess_name:
                emit = None
                if chess_twitch:
                    twitch_m = re.search(r'twitch\.tv/([^/?#]+)', chess_twitch)
                    if twitch_m:
                        emit = {"kind": "handle", "value": twitch_m.group(1)}

                findings.append(Finding(
                    kind="identity", source="sports_intel",
                    title="Chess.com: @" + handle + " → " + chess_name
                          + (" (" + chess_country + ")" if chess_country else ""),
                    url="https://www.chess.com/member/" + handle,
                    snippet="Chess.com: handle=" + handle
                            + " name=" + chess_name
                            + (" country=" + chess_country if chess_country else "")
                            + (" followers=" + str(chess_followers) if chess_followers else "")
                            + (" twitch=" + chess_twitch[:30] if chess_twitch else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "chess.com",
                          "value": handle,
                          "real_name": chess_name,
                          "country": chess_country,
                          "location": chess_location},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 2. Lichess.org API (keyless! — real name + country!)
    try:
        li_data: Any = await client.get_json(
            "https://lichess.org/api/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(li_data, dict) and li_data.get("id"):
            profile = li_data.get("profile") or {}
            li_name = profile.get("realName") or ""
            li_country = profile.get("country") or ""
            li_bio = profile.get("bio") or ""
            li_links = profile.get("links") or ""

            if li_name:
                emit = None
                if li_links:
                    # Could contain Twitter, GitHub, etc.
                    gh_m = re.search(r'github\.com/([^/?#\s]+)', li_links)
                    if gh_m:
                        emit = {"kind": "handle", "value": gh_m.group(1)}

                findings.append(Finding(
                    kind="identity", source="sports_intel",
                    title="Lichess: @" + handle + " → " + li_name
                          + (" (" + li_country + ")" if li_country else ""),
                    url="https://lichess.org/@/" + handle,
                    snippet="Lichess: handle=" + handle
                            + " name=" + li_name
                            + (" country=" + li_country if li_country else "")
                            + (" bio=" + li_bio[:30] if li_bio else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "lichess",
                          "value": handle,
                          "real_name": li_name,
                          "country": li_country},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 3. ESL Gaming (real name!)
    try:
        esl_resp = await client.get(
            "https://play.eslgaming.com/player/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if esl_resp.status_code == 200:
            html3 = esl_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            esl_name = re.sub(r'\s*[-–]\s*ESL.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if esl_name and esl_name.lower() != handle.lower() and "esl" not in esl_name.lower():
                findings.append(Finding(
                    kind="identity", source="sports_intel",
                    title="ESL Gaming: @" + handle + " → " + esl_name,
                    url="https://play.eslgaming.com/player/" + handle,
                    snippet="ESL Gaming: handle=" + handle + " name=" + esl_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "esl",
                          "value": handle,
                          "real_name": esl_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="sports_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
