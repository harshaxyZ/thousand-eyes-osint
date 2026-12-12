"""Letterboxd + Trakt + MyAnimeList — entertainment tracking with real names."""
from __future__ import annotations
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def letterboxd_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="letterboxd_intel: no handle")

    findings: list[Finding] = []

    # Letterboxd — always uses real names, og:title = "{Name}'s films - Letterboxd"
    try:
        resp = await client.get(
            f"https://letterboxd.com/{handle}/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            # Pattern: "{Name}'s films - Letterboxd"
            name_m = re.match(r"^(.+?)'s films", og_title, re.IGNORECASE)
            real_name = name_m.group(1).strip() if name_m else ""

            # Extract film count and stats
            films_m = re.search(r'(\d[\d,]*)\s+films', html, re.IGNORECASE)
            films_count = films_m.group(1) if films_m else ""
            # Bio
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            if real_name:
                findings.append(Finding(
                    kind="identity", source="letterboxd_intel",
                    title=f"Letterboxd: @{handle} → {real_name}",
                    url=f"https://letterboxd.com/{handle}/",
                    snippet=f"Letterboxd: name={real_name}" + (f" films={films_count}" if films_count else "") + (f" bio={og_desc[:60]}" if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "letterboxd",
                          "value": handle, "real_name": real_name, "films": films_count},
                ))
    except Exception:
        pass

    # Trakt.tv — real name in og:title
    try:
        trakt_resp = await client.get(
            f"https://trakt.tv/users/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if trakt_resp.status_code == 200:
            html2 = trakt_resp.text
            og_title2_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title2_m.group(1).strip() if og_title2_m else ""
            trakt_name = re.sub(r'\s*[-–]\s*Trakt.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if trakt_name and "trakt" not in trakt_name.lower() and len(trakt_name) > 2:
                findings.append(Finding(
                    kind="identity", source="letterboxd_intel",
                    title=f"Trakt.tv: @{handle} → {trakt_name}",
                    url=f"https://trakt.tv/users/{handle}",
                    snippet=f"Trakt.tv: name={trakt_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "trakt",
                          "value": handle, "real_name": trakt_name},
                ))
    except Exception:
        pass

    # MyAnimeList — real name in og:title
    try:
        mal_resp = await client.get(
            f"https://myanimelist.net/profile/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mal_resp.status_code == 200:
            html3 = mal_resp.text
            og_title3_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title3_m.group(1).strip() if og_title3_m else ""
            # Pattern: "{Name}'s Profile - MyAnimeList"
            mal_name_m = re.match(r"^(.+?)'s Profile", og_title3, re.IGNORECASE)
            mal_name = mal_name_m.group(1).strip() if mal_name_m else re.sub(r"\s*-\s*MyAnimeList.*", "", og_title3, flags=re.IGNORECASE).strip()

            if mal_name and "myanimelist" not in mal_name.lower() and len(mal_name) > 2:
                findings.append(Finding(
                    kind="identity", source="letterboxd_intel",
                    title=f"MyAnimeList: @{handle} → {mal_name}",
                    url=f"https://myanimelist.net/profile/{handle}",
                    snippet=f"MyAnimeList: name={mal_name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "myanimelist",
                          "value": handle, "real_name": mal_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"letterboxd_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
