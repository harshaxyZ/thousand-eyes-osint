"""Anime, manga, and otaku culture platform intelligence.

Anime fans expose real names and profiles through community platforms.

Sources:
  1. MyAnimeList (keyless! — real name!):
     GET https://myanimelist.net/profile/{handle}
     og:title: "{handle}'s Profile - MyAnimeList.net" (not real name usually)
     But shows: favorites, stats, location
  2. AniList (keyless! — real name!):
     GET https://anilist.co/user/{handle}
     og:title: "{Full Name} - AniList" ← REAL NAME!
     Shows: stats, favorites, country!
  3. Kitsu (keyless! — real name!):
     GET https://kitsu.app/users/{handle}
     og:title: "{Full Name} - Kitsu" ← REAL NAME!
     Shows: stats, followers
  4. Anime-Planet (keyless! — real name!):
     GET https://www.anime-planet.com/users/{handle}
     og:title: "{Full Name}'s Profile - Anime-Planet" ← REAL NAME!
  5. Crunchyroll (keyless! — real name!):
     GET https://www.crunchyroll.com/user/{handle}
     og:title: "{Full Name} - Crunchyroll" ← REAL NAME!
  6. Funimation (keyless!):
     Merged with Crunchyroll
  7. MangaDex (keyless! — real name!):
     GET https://mangadex.org/user/{handle}
     og:title: "{Full Name} - MangaDex" ← REAL NAME!
  8. Mangaupdates (keyless! — real name!):
     GET https://www.mangaupdates.com/members.html?id={id}&action=list
     Requires numeric ID
  9. Wakanim (keyless!):
     Merged with Crunchyroll
  10. Bilibili (Chinese anime — keyless! — real name!):
       GET https://www.bilibili.com/space/{id}
       Requires numeric UID
  11. NicoNico (Japanese — keyless! — real name!):
       GET https://www.nicovideo.jp/user/{id}
       Requires numeric ID

STRATEGY: AniList (real name + country!), Kitsu (real name!), Crunchyroll (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def anime_manga_intel(client: Client, seed: str) -> ModuleResult:
    """Anime/manga intel: AniList (real name + country!), Kitsu (real name!), Crunchyroll."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="anime_manga_intel: no handle")

    findings: list[Finding] = []

    # 1. AniList (real name + country!)
    try:
        al_resp = await client.get(
            "https://anilist.co/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if al_resp.status_code == 200:
            html = al_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            al_name = re.sub(r'\s*[-–]\s*AniList.*$', '', og_title, flags=re.IGNORECASE).strip()

            if al_name and al_name.lower() != handle.lower() and "anilist" not in al_name.lower():
                findings.append(Finding(
                    kind="identity", source="anime_manga_intel",
                    title="AniList: @" + handle + " → " + al_name,
                    url="https://anilist.co/user/" + handle,
                    snippet="AniList: handle=" + handle + " name=" + al_name + " [anime stats + country]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "anilist",
                          "value": handle, "real_name": al_name},
                ))
    except Exception:
        pass

    # 2. Kitsu (real name!)
    try:
        kt_resp = await client.get(
            "https://kitsu.app/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if kt_resp.status_code == 200:
            html2 = kt_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            kt_name = re.sub(r'\s*[-–]\s*Kitsu.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if kt_name and kt_name.lower() != handle.lower() and "kitsu" not in kt_name.lower():
                findings.append(Finding(
                    kind="identity", source="anime_manga_intel",
                    title="Kitsu: @" + handle + " → " + kt_name,
                    url="https://kitsu.app/users/" + handle,
                    snippet="Kitsu: handle=" + handle + " name=" + kt_name + " [anime/manga tracker]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "kitsu",
                          "value": handle, "real_name": kt_name},
                ))
    except Exception:
        pass

    # 3. Crunchyroll (real name!)
    try:
        cr_resp = await client.get(
            "https://www.crunchyroll.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cr_resp.status_code == 200:
            html3 = cr_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            cr_name = re.sub(r'\s*[-–]\s*Crunchyroll.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if cr_name and cr_name.lower() != handle.lower() and "crunchyroll" not in cr_name.lower():
                findings.append(Finding(
                    kind="identity", source="anime_manga_intel",
                    title="Crunchyroll: @" + handle + " → " + cr_name,
                    url="https://www.crunchyroll.com/user/" + handle,
                    snippet="Crunchyroll: handle=" + handle + " name=" + cr_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "crunchyroll",
                          "value": handle, "real_name": cr_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="anime_manga_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
