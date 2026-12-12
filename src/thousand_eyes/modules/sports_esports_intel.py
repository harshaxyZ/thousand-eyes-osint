"""Sports and esports platform arms – 15 arms."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def mlb_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.mlb.com/player/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | MLB.com", " - MLB.com")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mlb_intel",
            title=f"MLB: {h}",
            url=url,
            snippet=f"MLB player profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mlb", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def nfl_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.nfl.com/players/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | NFL.com", " - NFL.com")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="nfl_intel",
            title=f"NFL: {h}",
            url=url,
            snippet=f"NFL player profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "nfl", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def nba_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.nba.com/player/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | NBA.com", " - NBA.com")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="nba_intel",
            title=f"NBA: {h}",
            url=url,
            snippet=f"NBA player profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "nba", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def espn_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.espn.com/athlete/_/id/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - ESPN", " | ESPN")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="espn_intel",
            title=f"ESPN: {h}",
            url=url,
            snippet=f"ESPN athlete profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "espn", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def sofascore_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.sofascore.com/player/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - Sofascore", " | Sofascore")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="sofascore_intel",
            title=f"Sofascore: {h}",
            url=url,
            snippet=f"Sofascore player stats: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "sofascore", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def whoscored_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.whoscored.com/Players/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - WhoScored.com", " | WhoScored")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="whoscored_intel",
            title=f"WhoScored: {h}",
            url=url,
            snippet=f"WhoScored player stats: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "whoscored", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def transfermarkt_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.transfermarkt.com/{h}/profil/spieler/1"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - Transfermarkt", " | Transfermarkt")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="transfermarkt_intel",
            title=f"Transfermarkt: {h}",
            url=url,
            snippet=f"Transfermarkt player: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "transfermarkt", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def sportsreference_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.sports-reference.com/cfb/players/{h}.html"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Sports Reference", " - Sports Reference")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="sportsreference_intel",
            title=f"Sports Reference: {h}",
            url=url,
            snippet=f"Sports Reference player: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "sportsreference", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def liquipedia_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://liquipedia.net/counterstrike/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - Liquipedia Counter-Strike Wiki", " - Liquipedia")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="liquipedia_intel",
            title=f"Liquipedia: {h}",
            url=url,
            snippet=f"Liquipedia esports player: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "liquipedia", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def vlr_gg_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.vlr.gg/player/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " · VLR.gg", " - VLR.gg")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vlr_gg_intel",
            title=f"VLR.gg: {h}",
            url=url,
            snippet=f"Valorant esports player: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vlr_gg", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def hltv_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.hltv.org/player/1/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - HLTV.org", " | HLTV.org")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="hltv_intel",
            title=f"HLTV: {h}",
            url=url,
            snippet=f"HLTV CS:GO player: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hltv", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def aoeelo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    api_url = f"https://aoeelo.com/api/player/{h}"
    r = await client.get(api_url, headers=_UA)
    if r.status_code != 200:
        return ModuleResult()
    try:
        data = r.json()
    except Exception:
        return ModuleResult()
    name = data.get("name") or data.get("alias") or ""
    if not name:
        return ModuleResult()
    profile_url = f"https://aoeelo.com/player/{h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="aoeelo_intel",
        title=f"AoE ELO: {h}",
        url=profile_url,
        snippet=f"Age of Empires ELO player: {name}",
        evidence="api_response", tier=1,
        data={"class": "account", "platform": "aoeelo", "value": h,
              "url": profile_url, "display_name": name},
    )])

async def chess_speed_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.chess.com/member/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - Chess.com", " | Chess.com")
        if not title:
            return ModuleResult()
        # Also try rapid/blitz stats
        stats_url = f"https://api.chess.com/pub/player/{h}/stats"
        r2 = await client.get(stats_url, headers=_UA)
        snippet = f"Chess.com player profile: {title}"
        if r2.status_code == 200:
            try:
                stats = r2.json()
                rapid = stats.get("chess_rapid", {}).get("last", {}).get("rating")
                blitz = stats.get("chess_blitz", {}).get("last", {}).get("rating")
                if rapid or blitz:
                    snippet += f" (Rapid: {rapid}, Blitz: {blitz})"
            except Exception:
                pass
        return ModuleResult(findings=[Finding(
            kind="account", source="chess_speed_intel",
            title=f"Chess.com (speed): {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "chess_com", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def esportsearnings_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.esportsearnings.com/players/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Esports Earnings", " - Esports Earnings")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="esportsearnings_intel",
            title=f"Esports Earnings: {h}",
            url=url,
            snippet=f"Esports Earnings player: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "esportsearnings", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def gamersrdy_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://gamersrdy.com/player/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | GamersRdy", " - GamersRdy")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gamersrdy_intel",
            title=f"GamersRdy: {h}",
            url=url,
            snippet=f"GamersRdy player: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gamersrdy", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

