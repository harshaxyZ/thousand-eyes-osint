"""Sports celebrity, athlete profile, and fan community arms.

Passive public profile detection for sports athletes and fan platforms.
"""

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


async def espn_athlete_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ESPN athlete profile public page."""
        h = _h(seed)
        url = f"https://www.espn.com/nba/player/_/name/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            url = f"https://www.espn.com/soccer/player/_/name/{h}"
            r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | ESPN", " - ESPN")
        if not og:
            return ModuleResult()
        snippet = f"ESPN: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="espn_athlete_intel",
            title=f"ESPN: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "espn", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def sofascore_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SofaScore athlete search (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.sofascore.com/api/v1/search/all?q={h}&page=0",
            headers={"Accept": "application/json",
                     "User-Agent": "Mozilla/5.0"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        results = d.get("results") or []
        # Filter for player results
        players = [r for r in results if r.get("type") == "player"]
        if not players:
            return ModuleResult()
        player = players[0].get("entity") or {}
        name = player.get("name") or h
        team = ""
        team_obj = player.get("team") or {}
        if isinstance(team_obj, dict):
            team = team_obj.get("name") or ""
        nationality = player.get("nationality") or {}
        country = nationality.get("name") or "" if isinstance(nationality, dict) else ""
        player_id = player.get("id") or ""
        url = f"https://www.sofascore.com/player/{h}/{player_id}" if player_id else f"https://www.sofascore.com/search?q={h}"
        snippet = f"SofaScore: {name}"
        if team:
            snippet += f" — {team}"
        if country:
            snippet += f" / {country}"
        return ModuleResult(findings=[Finding(
            kind="account", source="sofascore_intel",
            title=f"SofaScore: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "sofascore", "value": h,
                  "url": url, "display_name": name, "team": team, "country": country},
        )])
    except Exception:
        return ModuleResult()

async def transfermarkt_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Transfermarkt football player profile."""
        h = _h(seed)
        url = f"https://www.transfermarkt.com/search?query={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Transfermarkt", " | Transfermarkt")
        if not og:
            return ModuleResult()
        snippet = f"Transfermarkt: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="transfermarkt_intel",
            title=f"Transfermarkt: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "transfermarkt", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def sports_reference_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Sports-Reference.com (baseball, basketball, football) player search."""
        h = _h(seed)
        # Try basketball-reference
        url = f"https://www.basketball-reference.com/search/search.fcgi?search={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            # Try baseball
            url = f"https://www.baseball-reference.com/search/search.fcgi?search={h}"
            r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Baseball Reference", " | Basketball Reference", " Stats and History")
        if not og:
            return ModuleResult()
        snippet = f"Sports Reference: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="sports_reference_intel",
            title=f"Sports Reference: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "sports_reference", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def nba_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """NBA player profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://stats.nba.com/players/allplayers/?Season=2024-25&SeasonType=Regular+Season&LeagueID=00&IsOnlyCurrentSeason=1",
            headers={"Accept": "application/json",
                     "Referer": "https://www.nba.com/"}
        )
        if r.status_code != 200:
            # Fallback: search page
            url = f"https://www.nba.com/search?q={h}"
            r2 = await client.get(url, headers=_UA)
            if r2.status_code == 200 and len(r2.text) > 500:
                og = _strip(_og(r2.text), " | NBA", " - NBA")
                if og:
                    return ModuleResult(findings=[Finding(
                        kind="account", source="nba_intel",
                        title=f"NBA: {og}",
                        url=url, snippet=f"NBA: {og}",
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "nba", "value": h,
                              "url": url, "display_name": og},
                    )])
            return ModuleResult()
        d = r.json() or {}
        # Find player in roster
        result_sets = d.get("resultSets") or []
        for rs in result_sets:
            rows = rs.get("rowSet") or []
            headers = rs.get("headers") or []
            for row in rows:
                if len(row) >= 3:
                    player_dict = dict(zip(headers, row))
                    name = player_dict.get("DISPLAY_FIRST_LAST") or ""
                    if h.replace("-", " ").lower() in name.lower():
                        pid = player_dict.get("PERSON_ID") or ""
                        url = f"https://www.nba.com/player/{pid}"
                        return ModuleResult(findings=[Finding(
                            kind="account", source="nba_intel",
                            title=f"NBA: {name}",
                            url=url, snippet=f"NBA: {name} (player ID {pid})",
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": "nba", "value": h,
                                  "url": url, "display_name": name, "player_id": pid},
                        )])
        return ModuleResult()
    except Exception:
        return ModuleResult()

async def fifa_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """FIFA player statistics search."""
        h = _h(seed)
        url = f"https://www.fifa.com/fifaplus/en/articles/search?text={h}&type=player"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | FIFA", " - FIFA")
        if not og:
            return ModuleResult()
        snippet = f"FIFA: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="fifa_intel",
            title=f"FIFA: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "fifa", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def chess_com_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Chess.com player stats (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.chess.com/pub/player/{h}/stats",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        # Extract ratings
        rapid = d.get("chess_rapid", {}).get("last", {}).get("rating") or 0 if isinstance(d.get("chess_rapid"), dict) else 0
        blitz = d.get("chess_blitz", {}).get("last", {}).get("rating") or 0 if isinstance(d.get("chess_blitz"), dict) else 0
        bullet = d.get("chess_bullet", {}).get("last", {}).get("rating") or 0 if isinstance(d.get("chess_bullet"), dict) else 0
        # Get profile too
        r2 = await client.get(
            f"https://api.chess.com/pub/player/{h}",
            headers={"Accept": "application/json"}
        )
        name = ""
        location = ""
        if r2.status_code == 200:
            p = r2.json() or {}
            name = p.get("name") or ""
            location = p.get("location") or ""
        url = f"https://www.chess.com/member/{h}"
        snippet = f"Chess.com: {name or h}"
        if rapid or blitz or bullet:
            ratings = []
            if rapid:
                ratings.append(f"rapid {rapid}")
            if blitz:
                ratings.append(f"blitz {blitz}")
            if bullet:
                ratings.append(f"bullet {bullet}")
            snippet += f" — {', '.join(ratings)}"
        if location:
            snippet += f" / {location}"
        return ModuleResult(findings=[Finding(
            kind="account", source="chess_com_deep_intel",
            title=f"Chess.com: {name or h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "chess_com", "value": h,
                  "url": url, "display_name": h, "real_name": name,
                  "rapid": rapid, "blitz": blitz, "bullet": bullet},
        )])
    except Exception:
        return ModuleResult()

async def lichess_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Lichess chess player (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://lichess.org/api/user/{h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        username = d.get("username") or h
        real_name = d.get("profile", {}).get("realName") or "" if isinstance(d.get("profile"), dict) else ""
        country = d.get("profile", {}).get("country") or "" if isinstance(d.get("profile"), dict) else ""
        bio = d.get("profile", {}).get("bio") or "" if isinstance(d.get("profile"), dict) else ""
        perfs = d.get("perfs") or {}
        blitz_rating = perfs.get("blitz", {}).get("rating") or 0 if isinstance(perfs.get("blitz"), dict) else 0
        rapid_rating = perfs.get("rapid", {}).get("rating") or 0 if isinstance(perfs.get("rapid"), dict) else 0
        online = d.get("online") or False
        url = f"https://lichess.org/@/{username}"
        snippet = f"Lichess: {real_name or username}"
        ratings = []
        if rapid_rating:
            ratings.append(f"rapid {rapid_rating}")
        if blitz_rating:
            ratings.append(f"blitz {blitz_rating}")
        if ratings:
            snippet += f" — {', '.join(ratings)}"
        if country:
            snippet += f" / {country}"
        return ModuleResult(findings=[Finding(
            kind="account", source="lichess_deep_intel",
            title=f"Lichess: {real_name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lichess", "value": h,
                  "url": url, "display_name": username, "real_name": real_name,
                  "blitz": blitz_rating, "rapid": rapid_rating, "country": country},
        )])
    except Exception:
        return ModuleResult()

async def faceit_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """FACEIT CS2/esports profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://open.faceit.com/data/v4/players?nickname={h}",
            headers={"Accept": "application/json",
                     "Authorization": "Bearer "}
        )
        if r.status_code == 200:
            d = r.json() or {}
            player_id = d.get("player_id") or ""
            nickname = d.get("nickname") or h
            country = d.get("country") or ""
            games = d.get("games") or {}
            cs_data = games.get("cs2") or games.get("csgo") or {}
            elo = cs_data.get("faceit_elo") or 0 if isinstance(cs_data, dict) else 0
            level = cs_data.get("skill_level") or 0 if isinstance(cs_data, dict) else 0
            url = f"https://www.faceit.com/en/players/{nickname}"
            snippet = f"FACEIT: {nickname}"
            if elo:
                snippet += f" — ELO {elo}"
            if level:
                snippet += f", level {level}"
            if country:
                snippet += f" / {country}"
            return ModuleResult(findings=[Finding(
                kind="account", source="faceit_deep_intel",
                title=f"FACEIT: {nickname}",
                url=url, snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "faceit", "value": h,
                      "url": url, "display_name": nickname, "elo": elo,
                      "level": level, "country": country},
            )])
        # Fallback
        url2 = f"https://www.faceit.com/en/players/{h}"
        r2 = await client.get(url2, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        og = _strip(_og(r2.text), " | FACEIT", " - FACEIT")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="faceit_deep_intel",
            title=f"FACEIT: {og}",
            url=url2, snippet=f"FACEIT: {og}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "faceit", "value": h,
                  "url": url2, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def op_gg_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """OP.GG League of Legends rank profile."""
        h = _h(seed)
        url = f"https://www.op.gg/summoners/na/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - OP.GG", " | OP.GG")
        if not og:
            return ModuleResult()
        # Extract rank
        rank_m = re.search(r'(Iron|Bronze|Silver|Gold|Platinum|Emerald|Diamond|Master|Grandmaster|Challenger)\s+([IVX]+)', r.text, re.I)
        snippet = f"OP.GG: {og}"
        if rank_m:
            snippet += f" — {rank_m.group(1)} {rank_m.group(2)}"
        return ModuleResult(findings=[Finding(
            kind="account", source="op_gg_deep_intel",
            title=f"OP.GG: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "op_gg", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def trackmania_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Trackmania player profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://trackmania.io/api/players/{h}",
            headers={"Accept": "application/json",
                     "User-Agent": "thousand-eyes/1.0"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("displayname") or h
        trophies = d.get("trophies") or {}
        trophy_count = trophies.get("trophyCount") or 0 if isinstance(trophies, dict) else 0
        url = f"https://trackmania.io/#/player/{h}"
        snippet = f"Trackmania.io: {name}"
        if trophy_count:
            snippet += f" — {trophy_count} trophies"
        return ModuleResult(findings=[Finding(
            kind="account", source="trackmania_intel",
            title=f"Trackmania: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "trackmania", "value": h,
                  "url": url, "display_name": name, "trophies": trophy_count},
        )])
    except Exception:
        return ModuleResult()

