"""Chess platform OSINT — Chess.com and Lichess real-name extraction.

Both Chess.com and Lichess expose public REST APIs that return real names,
country codes, bios, and rating history with no authentication required.
Chess.com also exposes linked social accounts (Twitch, Twitter).
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def chess_gaming_intel(client: Client, seed: str) -> ModuleResult:
    """Chess.com + Lichess profile OSINT: real name, country, rating."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="chess_gaming_intel: no handle")

    findings: list[Finding] = []

    # 1. Chess.com public API (keyless)
    try:
        cc = await client.get_json(
            f"https://api.chess.com/pub/player/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(cc, dict) and cc.get("@id"):
            name = cc.get("name") or ""
            username = cc.get("username") or handle
            location = cc.get("location") or ""
            country_url = cc.get("country") or ""
            title = cc.get("title") or ""
            followers = cc.get("followers") or 0
            profile_url = f"https://www.chess.com/member/{username}"

            findings.append(Finding(
                kind="account", source="chess_gaming_intel",
                title=f"Chess.com: {name or username}" + (f" [{title}]" if title else ""),
                url=profile_url,
                snippet=f"name={name} location={location} followers={followers}",
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "chessdotcom", "value": username},
            ))

            if name and name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="chess_gaming_intel",
                    title=f"Chess.com real name: {name}",
                    url=profile_url,
                    snippet=f"Chess.com name field: {name}",
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": name},
                ))

            if location:
                findings.append(Finding(
                    kind="identity", source="chess_gaming_intel",
                    title=f"Chess.com location: {location}",
                    url=profile_url,
                    snippet=f"Chess.com location={location}",
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": location},
                ))

            if country_url:
                country_code = country_url.rstrip("/").split("/")[-1]
                findings.append(Finding(
                    kind="signal", source="chess_gaming_intel",
                    title=f"Chess.com country: {country_code}",
                    url=profile_url,
                    snippet=f"country={country_code}",
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": f"Country: {country_code}"},
                ))
    except Exception:
        pass

    # 2. Lichess open API (keyless)
    try:
        lc = await client.get_json(
            f"https://lichess.org/api/user/{handle}",
            headers={"Accept": "application/json"},
        )
        if isinstance(lc, dict) and lc.get("id"):
            profile = lc.get("profile") or {}
            lc_name = profile.get("realName") or ""
            lc_location = profile.get("location") or ""
            lc_bio = profile.get("bio") or ""
            lc_country = profile.get("country") or ""
            lc_title = lc.get("title") or ""
            lc_username = lc.get("username") or handle
            lc_url = f"https://lichess.org/@/{lc_username}"

            if lc_name or lc_location or lc_bio:
                findings.append(Finding(
                    kind="account", source="chess_gaming_intel",
                    title=f"Lichess: @{lc_username}" + (f" [{lc_title}]" if lc_title else ""),
                    url=lc_url,
                    snippet=f"name={lc_name} location={lc_location}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "lichess", "value": lc_username},
                ))

                if lc_name:
                    findings.append(Finding(
                        kind="identity", source="chess_gaming_intel",
                        title=f"Lichess real name: {lc_name}",
                        url=lc_url,
                        snippet=f"Lichess realName={lc_name}",
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": lc_name},
                    ))

                if lc_location:
                    findings.append(Finding(
                        kind="identity", source="chess_gaming_intel",
                        title=f"Lichess location: {lc_location}",
                        url=lc_url,
                        snippet=f"Lichess location={lc_location}",
                        evidence="profile_page", tier=2,
                        data={"class": "geo", "value": lc_location},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"chess_gaming_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
