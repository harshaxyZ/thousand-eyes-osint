"""Gaming deep intelligence — Steam, PSN, Xbox, Battle.net, Epic Games, gaming profiles.

Gaming platforms reveal:
  - Real names (in some profiles)
  - Connected friends (network graph)
  - Gaming habits (active hours → timezone!)
  - Cross-platform identifiers

  1. Steam profile (keyless):
     GET https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/?steamids={id}&key=...
     Key required for most, but HTML scrape:
     GET https://steamcommunity.com/id/{handle}
     og:title: "{Name} :: Steam Community"
     Also: GET https://steamcommunity.com/id/{handle}/?xml=1
     Returns XML: steamID, steamID64, onlineState, stateMessage, privacyState,
                  realname, location, summary, membersince

  2. Xbox Gamertag (keyless HTML):
     GET https://www.xboxgamertag.com/search/{handle}
     GET https://account.xbox.com/en-US/Profile?gamertag={handle}
     Returns: gamerpic, gamerscore, bio, country

  3. PSN (PlayStation Network):
     GET https://psnprofiles.com/{handle}
     PSNProfiles community page (not official API, but rich data)
     og:title: "PSN trophies for {Name}"
     Countries, joined date, total trophies

  4. Battle.net (Blizzard):
     GET https://us.battle.net/oauth/authorize? (requires OAuth)
     But: Raider.io for WoW data (keyless)
     GET https://raider.io/api/v1/characters/profile?region=us&realm={realm}&name={char}&fields=gear

  5. Epic Games / Fortnite:
     GET https://fortnitetracker.com/profile/all/{handle}
     og:title includes player name
     GET https://fortnitestats.com/profile/{handle}/pc

  6. League of Legends (Riot):
     GET https://www.op.gg/summoners/na/{handle} (op.gg, keyless)
     Returns: level, rank, win rate
     Leagueofgraphs.com also keyless

  7. Chess platforms:
     chess.com (already in chess_profiles arm)
     Lichess (already covered)
     But: chesscombination with chess24, chess24.com

  8. ESports profiles:
     Liquipedia (Wikipedia for esports)
     GET https://liquipedia.net/counterstrike/{handle}
     GET https://www.hltv.org/player/{id}/{handle} (CS:GO stats)
     Vlr.gg for VALORANT

  9. Nintendo (limited public data):
     GET https://www.nintendo.com/en-US/online/my-ninty/ (requires auth)

  10. GOG (Good Old Games):
      GET https://www.gog.com/u/{handle}
      og:title: "{Name} - GOG.com"
      Returns: joined date, country, games owned count
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def gaming_deep2(client: Client, seed: str) -> ModuleResult:
    """Gaming deep intel: Steam XML, PSNProfiles, Xbox gamertag, GOG, op.gg."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_deep2: no handle")

    findings: list[Finding] = []

    # 1. Steam community XML
    try:
        steam_resp = await client.get(
            "https://steamcommunity.com/id/" + handle + "/?xml=1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if steam_resp.status_code == 200 and steam_resp.text:
            xml = steam_resp.text
            # Parse key fields from XML
            realname_m = re.search(r'<realname>([^<]+)</realname>', xml)
            location_m = re.search(r'<location>([^<]+)</location>', xml)
            membersince_m = re.search(r'<membersince>([^<]+)</membersince>', xml)
            steamid64_m = re.search(r'<steamID64>(\d+)</steamID64>', xml)
            privacystate_m = re.search(r'<privacyState>([^<]+)</privacyState>', xml)
            summary_m = re.search(r'<summary><!?\[?CDATA\[?([^\]]{0,200})', xml)

            if steamid64_m:
                steam64 = steamid64_m.group(1)
                realname = realname_m.group(1).strip() if realname_m else ""
                location = location_m.group(1).strip() if location_m else ""
                since = membersince_m.group(1).strip() if membersince_m else ""
                privacy = privacystate_m.group(1).strip() if privacystate_m else ""

                findings.append(Finding(
                    kind="account", source="gaming_deep2",
                    title="Steam: @" + handle + " id64=" + steam64[:10] + "..."
                          + (" | " + realname if realname else "")
                          + (" | " + location if location else ""),
                    url="https://steamcommunity.com/id/" + handle,
                    snippet="Steam: steamid64=" + steam64 + " realname=" + realname
                            + " location=" + location + " since=" + since,
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "steam",
                          "value": steam64},
                ))

                if realname and realname.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="gaming_deep2",
                        title="Steam real name: " + realname,
                        url="https://steamcommunity.com/id/" + handle,
                        snippet="Steam profile realname=" + realname,
                        evidence="api_check", tier=1,
                        data={"class": "name", "value": realname},
                    ))
    except Exception:
        pass

    # 2. PSN Profiles
    try:
        psn_resp = await client.get(
            "https://psnprofiles.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if psn_resp.status_code == 200:
            html = psn_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            if og_title_m and "PSN" in og_title_m.group(1):
                title = og_title_m.group(1)
                # Extract trophy count
                trophies_m = re.search(r'(\d+)\s*trophies?', title, re.I)
                trophies = trophies_m.group(1) if trophies_m else ""

                findings.append(Finding(
                    kind="account", source="gaming_deep2",
                    title="PSN: " + handle + (" | " + trophies + " trophies" if trophies else ""),
                    url="https://psnprofiles.com/" + handle,
                    snippet="PSNProfiles: " + title[:80],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "psn"},
                ))
    except Exception:
        pass

    # 3. GOG profile
    try:
        gog_resp = await client.get(
            "https://www.gog.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gog_resp.status_code == 200:
            html = gog_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            if og_title_m and "gog.com" not in og_title_m.group(1).lower()[:6]:
                gog_title = og_title_m.group(1)
                name_m = re.match(r'^([^-]+?)(?:\s+-\s+GOG)', gog_title)
                gog_name = name_m.group(1).strip() if name_m else ""

                if gog_name:
                    findings.append(Finding(
                        kind="account", source="gaming_deep2",
                        title="GOG: " + gog_name,
                        url="https://www.gog.com/u/" + handle,
                        snippet="GOG profile: " + gog_title[:80],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "gog"},
                    ))
    except Exception:
        pass

    # 4. League of Legends via op.gg
    try:
        opgg_resp = await client.get(
            "https://www.op.gg/summoners/na/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if opgg_resp.status_code == 200:
            html = opgg_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]+)"', html)
            if og_title_m and "op.gg" not in og_title_m.group(1).lower()[:8]:
                findings.append(Finding(
                    kind="account", source="gaming_deep2",
                    title="League of Legends (op.gg): " + og_title_m.group(1)[:60],
                    url="https://www.op.gg/summoners/na/" + handle,
                    snippet="op.gg: " + (og_desc_m.group(1)[:80] if og_desc_m else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "leagueoflegends"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gaming_deep2: no gaming profiles for: " + handle)
    return ModuleResult(findings=findings)
