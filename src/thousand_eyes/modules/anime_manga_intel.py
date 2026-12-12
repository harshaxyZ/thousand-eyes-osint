from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def anime_manga_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="anime_manga_intel: no handle")
    findings: list[Finding] = []

    # AniList — GraphQL public API
    try:
        query = '{"query":"query{User(name:\\"%s\\"){name siteUrl about{...on UserAbout{full_name:name}}}}"}'
        resp = await client.post_json(
            "https://graphql.anilist.co",
            {"query": f'query{{User(name:"{handle}"){{name siteUrl}}}}'},
        )
        if resp and resp.status_code == 200:
            al_data = resp.json()
            user = (al_data.get("data") or {}).get("User") or {}
            if user.get("name"):
                findings.append(Finding(
                    kind="identity", source="anime_manga_intel",
                    title=f"AniList: @{handle} exists",
                    url=user.get("siteUrl", f"https://anilist.co/user/{handle}"),
                    snippet=f"AniList account confirmed: {handle}",
                    evidence="api_keyed", tier=1,
                    data={"class": "identity", "platform": "anilist", "value": handle},
                ))
    except Exception:
        pass

    # MyAnimeList — og:title scrape
    try:
        mal_resp = await client.get(
            f"https://myanimelist.net/profile/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mal_resp.status_code == 200:
            html = mal_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r"\s*'s Profile.*$", '', m.group(1), flags=re.IGNORECASE).strip()
                name = re.sub(r'\s*[-–|]\s*(MyAnimeList|MAL).*$', '', name, flags=re.IGNORECASE).strip()
                if name and len(name) > 2:
                    findings.append(Finding(
                        kind="identity", source="anime_manga_intel",
                        title=f"MyAnimeList: @{handle} → {name}",
                        url=f"https://myanimelist.net/profile/{handle}",
                        snippet=f"MAL: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "myanimelist", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"anime_manga_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
