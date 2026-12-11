"""Gaming identity OSINT — PSN, Xbox Live, Battle.net, Epic Games.

Gaming platforms are rich identity sources because:
  1. PSN (PlayStation Network):
     - Public API (keyless): profile lookup by username
     - GET https://ps.psnprofiles.com/data.php?ajax=1&action=profile&id={handle}
     PSNProfiles.com (community stat tracker): name, games, trophies
     GET https://psnprofiles.com/{handle} scrape: country flag, lang
  2. Xbox Live / Gamertag:
     - Xbox profile lookup (semi-public): xboxgamertag.com
     GET https://xboxgamertag.com/{handle} scrape: gamerscore, country
  3. Battle.net:
     - Blizzard Battle.net profiles: limited public data
     - battlefy.com (Blizzard tournament platform): name, country
  4. Epic Games / Fortnite:
     - Fortnite-stats.com (community tracker): username lookup
     - Tracker.gg lookup: win rates, season data
  5. Razer Cortex:
     - Public gamertag: razerzone.com/cortex/community
  6. Rockstar Games Social Club:
     - Public profile: socialclub.rockstargames.com/member/{handle}
  7. Origin / EA App:
     - Public profile: https://www.ea.com/games/library
  8. GOG.com:
     - Public profile: https://www.gog.com/u/{handle}

Gaming handles + timezone from activity = location inference.
Gaming identity is typically:
  - Same as social handle (username consistency pattern)
  - Linked to email (Xbox/PSN requires email registration)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def gaming_identity(client: Client, seed: str) -> ModuleResult:
    """Gaming platform identity: PSN + Xbox + Rockstar + GOG."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_identity: no handle")

    findings: list[Finding] = []

    # 1. PSNProfiles.com scrape (community tracker)
    try:
        psn_resp = await client.get(
            "https://psnprofiles.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if psn_resp.status_code == 200:
            html = psn_resp.text
            psn_title_m = re.search(r'<title>([^<]{3,80})</title>', html)
            # Country from flag image
            country_m = re.search(r'title="([A-Za-z]{2,50})" class="[^"]*country[^"]*"', html)
            # Trophies: "1,234 Trophies"
            trophies_m = re.search(r'([\d,]+)\s+Trophies?', html)
            # Level
            level_m = re.search(r'Level\s+(\d+)', html)

            if psn_title_m and "PSN" in psn_title_m.group(1):
                psn_name = psn_title_m.group(1).replace("'s PSN Profile", "").replace(" - PSNProfiles.com", "").strip()
                country = country_m.group(1) if country_m else ""
                trophies = trophies_m.group(1) if trophies_m else ""
                level = level_m.group(1) if level_m else ""

                findings.append(Finding(
                    kind="account", source="gaming_identity",
                    title="PlayStation Network: " + psn_name
                          + (" (Lv." + level + ")" if level else "")
                          + (" (" + trophies + " trophies)" if trophies else "")
                          + (" [" + country + "]" if country else ""),
                    url="https://psnprofiles.com/" + handle,
                    snippet="PSN: gamer=" + psn_name + " country=" + country
                            + " trophies=" + trophies + " level=" + level,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "psn"},
                ))
                if country:
                    findings.append(Finding(
                        kind="identity", source="gaming_identity",
                        title="PSN country: " + country,
                        url="https://psnprofiles.com/" + handle,
                        snippet="PSN geo=country:" + country,
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": country},
                    ))
    except Exception:
        pass

    # 2. Xbox Gamertag lookup
    try:
        xbox_resp = await client.get(
            "https://xboxgamertag.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if xbox_resp.status_code == 200:
            html = xbox_resp.text
            xbox_title_m = re.search(r'<title>([^<]{3,80})</title>', html)
            xbox_gs_m = re.search(r'Gamerscore[^\d]*(\d[\d,]+)', html, re.I)
            if xbox_title_m and handle.lower() in xbox_title_m.group(1).lower():
                gs = xbox_gs_m.group(1) if xbox_gs_m else ""
                findings.append(Finding(
                    kind="account", source="gaming_identity",
                    title="Xbox Live Gamertag: " + handle
                          + (" (GS: " + gs + ")" if gs else ""),
                    url="https://xboxgamertag.com/" + handle,
                    snippet="Xbox gamertag=" + handle + " gamerscore=" + gs,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "xbox"},
                ))
    except Exception:
        pass

    # 3. Rockstar Social Club profile
    try:
        rsc_resp = await client.get(
            "https://socialclub.rockstargames.com/member/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if rsc_resp.status_code == 200:
            html = rsc_resp.text
            rsc_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if rsc_title_m and handle.lower() in rsc_title_m.group(1).lower():
                findings.append(Finding(
                    kind="account", source="gaming_identity",
                    title="Rockstar Social Club: " + handle,
                    url="https://socialclub.rockstargames.com/member/" + handle,
                    snippet="Rockstar Social Club profile=" + handle,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "rockstar"},
                ))
    except Exception:
        pass

    # 4. GOG profile
    try:
        gog_resp = await client.get(
            "https://www.gog.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if gog_resp.status_code == 200:
            html = gog_resp.text
            gog_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if gog_title_m and handle.lower() in gog_title_m.group(1).lower():
                findings.append(Finding(
                    kind="account", source="gaming_identity",
                    title="GOG.com: " + handle,
                    url="https://www.gog.com/u/" + handle,
                    snippet="GOG profile=" + handle,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "gog"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gaming_identity: no gaming profile for: " + handle)
    return ModuleResult(findings=findings)
