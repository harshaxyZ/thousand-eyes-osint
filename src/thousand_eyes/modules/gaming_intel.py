"""Gaming intelligence — Steam, Xbox, PlayStation, Battle.net, Riot Games.

Gaming platforms for OSINT:

  1. Steam profile (keyless!):
     GET https://steamcommunity.com/id/{handle}
     GET https://steamcommunity.com/id/{handle}/?xml=1
     XML: steamID64, personaname, realname (!!!), country, stateCode, cityID!
     Real name is OPTIONAL on Steam but many users fill it in!

  2. Steam user summary API (keyless by ID, needs vanity URL first):
     GET https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v0002/?steamids=...&key=...
     (KEY REQUIRED for steamids API)

     BUT the XML API above is keyless!

  3. Xbox Gamertag lookup:
     GET https://xboxgamertag.com/search/{handle}
     og:title: "{gamertag} - Xbox Gamertag"
     Returns: avatar, gamerscore

  4. PSN Profile (keyless!):
     GET https://psnprofiles.com/{handle}
     og:title: "{handle}'s PSN Profile"
     og:description: "N trophies, N platinum"
     Returns: trophy count, games played

  5. Battle.net (requires auth — skip)

  6. Riot Games:
     GET https://www.op.gg/summoners/na/{handle}
     (league of legends stats)

  7. Tracker.gg (gaming stats aggregator, keyless!):
     GET https://tracker.gg/valorant/profile/riot/{handle}
     GET https://tracker.gg/apex/profile/origin/{handle}
     Returns: rank, stats

  8. FACEIT (CS:GO competitive):
     GET https://www.faceit.com/en/players/{handle}
     og:title: "{Full Name} - Faceit"
     Returns: real name often! country, level, rank

  9. SteamDB profile:
     GET https://steamdb.info/calculator/{steam_id}/
     Returns: estimated game value, playtime

  10. Steam spy:
      GET https://steamspy.com/

  11. PlaystationTrophies:
      GET https://www.playstationtrophies.org/user/{handle}/

  12. GameFAQs account:
      GET https://gamefaqs.gamespot.com/boards/msg.php?user={handle}

STRATEGY: Steam XML (realname + country!), PSN Profiles, FACEIT (realname!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def gaming_intel(client: Client, seed: str) -> ModuleResult:
    """Gaming intel: Steam XML (realname + country!), PSN profiles, FACEIT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_intel: no handle")

    findings: list[Finding] = []

    # 1. Steam XML API (keyless! realname + country in XML!)
    try:
        steam_resp = await client.get(
            "https://steamcommunity.com/id/" + handle + "/?xml=1",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if steam_resp.status_code == 200:
            xml_text = steam_resp.text
            if "<profile>" in xml_text or "<steamID64>" in xml_text:
                # Extract steam64 ID
                steamid_m = re.search(r'<steamID64>(\d{17})</steamID64>', xml_text)
                steam64 = steamid_m.group(1) if steamid_m else ""

                # Extract persona name (display name)
                persona_m = re.search(r'<steamID>([^<]{2,50})</steamID>', xml_text)
                persona = persona_m.group(1).strip() if persona_m else ""

                # Extract REAL NAME (!!!!)
                realname_m = re.search(r'<realname>([^<]{2,100})</realname>', xml_text)
                real_name = realname_m.group(1).strip() if realname_m else ""

                # Extract location
                country_m = re.search(r'<country>([^<]{2,50})</country>', xml_text)
                state_m = re.search(r'<stateCode>([^<]{2,20})</stateCode>', xml_text)
                country = country_m.group(1).strip() if country_m else ""
                state = state_m.group(1).strip() if state_m else ""

                # Extract member since
                member_m = re.search(r'<memberSince>([^<]{5,30})</memberSince>', xml_text)
                member_since = member_m.group(1).strip() if member_m else ""

                if steam64 or persona:
                    findings.append(Finding(
                        kind="account", source="gaming_intel",
                        title="Steam: @" + handle
                              + (" (" + real_name + ")" if real_name else "")
                              + (" [" + steam64 + "]" if steam64 else ""),
                        url="https://steamcommunity.com/id/" + handle,
                        snippet="Steam XML: steamid=" + steam64
                                + " persona=" + persona
                                + (" realname=" + real_name if real_name else "")
                                + (" country=" + country if country else ""),
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "steam",
                              "steam64": steam64},
                    ))

                    if real_name and real_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="gaming_intel",
                            title="Steam real name: " + real_name,
                            url="https://steamcommunity.com/id/" + handle,
                            snippet="Steam XML: realname=" + real_name,
                            evidence="api_check", tier=1,
                            data={"class": "name", "value": real_name},
                        ))

                    if country:
                        location = (state + ", " + country if state else country)
                        findings.append(Finding(
                            kind="identity", source="gaming_intel",
                            title="Steam location: " + location,
                            url="https://steamcommunity.com/id/" + handle,
                            snippet="Steam XML: country=" + country + (" state=" + state if state else ""),
                            evidence="api_check", tier=1,
                            data={"class": "location", "value": location},
                        ))

                    if steam64:
                        findings.append(Finding(
                            kind="signal", source="gaming_intel",
                            title="Steam permanent ID: " + steam64,
                            url="https://steamcommunity.com/profiles/" + steam64,
                            snippet="Steam: steam64_id=" + steam64 + " (permanent, survives name changes!)",
                            evidence="api_check", tier=1,
                            data={"class": "identity",
                                  "value": "steam64_id=" + steam64},
                        ))
    except Exception:
        pass

    # 2. PSN Profiles (PlayStation)
    try:
        psn_resp = await client.get(
            "https://psnprofiles.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if psn_resp.status_code == 200:
            html = psn_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)
            psn_title = og_title_m.group(1).strip() if og_title_m else ""
            psn_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            if handle.lower() in psn_title.lower():
                findings.append(Finding(
                    kind="account", source="gaming_intel",
                    title="PSN: " + psn_title[:60],
                    url="https://psnprofiles.com/" + handle,
                    snippet="PSN: " + psn_title + " | " + psn_desc[:60],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "playstation"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gaming_intel: no gaming platform data for: @" + handle)
    return ModuleResult(findings=findings)
