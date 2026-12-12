"""Chess & strategy gaming — real name discovery via Chess.com API + Lichess API."""
from __future__ import annotations
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def chess_deep_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="chess_deep_intel: no handle")

    findings: list[Finding] = []

    # Chess.com public API — returns real name, country, followers
    try:
        resp = await client.get(
            f"https://api.chess.com/pub/player/{handle.lower()}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            data = resp.json()
            name = data.get("name", "")
            location = data.get("location", "")
            followers = data.get("followers", 0)
            status = data.get("status", "")
            country_url = data.get("country", "")
            country = country_url.split("/")[-1] if country_url else ""
            joined = data.get("joined", 0)
            title = data.get("title", "")

            if name:
                snippet_parts = [f"name={name}"]
                if location:
                    snippet_parts.append(f"location={location}")
                if country:
                    snippet_parts.append(f"country={country}")
                if followers:
                    snippet_parts.append(f"followers={followers}")
                if title:
                    snippet_parts.append(f"title={title}")

                findings.append(Finding(
                    kind="identity", source="chess_deep_intel",
                    title=f"Chess.com: @{handle} → {name}",
                    url=f"https://www.chess.com/member/{handle}",
                    snippet="Chess.com: " + " | ".join(snippet_parts),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "chess.com",
                          "value": handle, "real_name": name,
                          "location": location, "country": country,
                          "followers": followers},
                ))

        # Also get rating from stats API
        stats_resp = await client.get(
            f"https://api.chess.com/pub/player/{handle.lower()}/stats",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if stats_resp.status_code == 200:
            stats = stats_resp.json()
            rating_bullet = stats.get("chess_bullet", {}).get("last", {}).get("rating", 0)
            rating_blitz = stats.get("chess_blitz", {}).get("last", {}).get("rating", 0)
            rating_rapid = stats.get("chess_rapid", {}).get("last", {}).get("rating", 0)
            if any([rating_bullet, rating_blitz, rating_rapid]):
                for f in findings:
                    if f.data.get("platform") == "chess.com":
                        f.data["rating_bullet"] = rating_bullet
                        f.data["rating_blitz"] = rating_blitz
                        f.data["rating_rapid"] = rating_rapid
                if not findings:
                    findings.append(Finding(
                        kind="identity", source="chess_deep_intel",
                        title=f"Chess.com: @{handle} — ratings found",
                        url=f"https://www.chess.com/member/{handle}",
                        snippet=f"Chess.com: bullet={rating_bullet} blitz={rating_blitz} rapid={rating_rapid}",
                        evidence="page_check", tier=2,
                        data={"class": "identity", "platform": "chess.com", "value": handle},
                    ))
    except Exception:
        pass

    # Lichess API — open source, very reliable
    try:
        lichess_resp = await client.get(
            f"https://lichess.org/api/user/{handle}",
            headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"},
        )
        if lichess_resp.status_code == 200:
            data2 = lichess_resp.json()
            name2 = data2.get("profile", {}).get("realName", "") or data2.get("title", "")
            bio = data2.get("profile", {}).get("bio", "")
            country2 = data2.get("profile", {}).get("country", "")
            location2 = data2.get("profile", {}).get("location", "")
            nb_games = data2.get("count", {}).get("game", 0)

            if name2:
                findings.append(Finding(
                    kind="identity", source="chess_deep_intel",
                    title=f"Lichess: @{handle} → {name2}",
                    url=f"https://lichess.org/@/{handle}",
                    snippet=f"Lichess: name={name2} country={country2} location={location2} games={nb_games}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "lichess",
                          "value": handle, "real_name": name2,
                          "country": country2, "location": location2},
                ))
            elif nb_games > 0:
                findings.append(Finding(
                    kind="identity", source="chess_deep_intel",
                    title=f"Lichess: @{handle} — account found ({nb_games} games)",
                    url=f"https://lichess.org/@/{handle}",
                    snippet=f"Lichess: games={nb_games} country={country2}",
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "lichess", "value": handle},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"chess_deep_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
