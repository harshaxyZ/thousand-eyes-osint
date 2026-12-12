"""Film, TV, anime, and entertainment platform intelligence — 15 arms.

Covers film/TV trackers (IMDb, Letterboxd, iCheckMovies, FilmAffinity, Trakt, Simkl),
anime/manga trackers (Anime-Planet, MyAnimeList, AniList, AniDB, Kitsu),
and movie critic/review platforms (Criticker, Metacritic, Rotten Tomatoes, Fandango).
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
        html,
        re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. imdb_intel
# ---------------------------------------------------------------------------
async def imdb_intel(client: Client, seed: str) -> ModuleResult:
    """IMDb person profile search."""
    h = _h(seed)
    url = f"https://v3.sg.media-imdb.com/suggestion/x/{h}.json?includeVideos=0"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        d = r.json()
        first = d.get("d", [{}])[0] if d.get("d") else {}
        name = first.get("l", "")
        imdb_id = first.get("id", "")
        if not name or not imdb_id:
            return ModuleResult()
        profile_url = f"https://www.imdb.com/name/{imdb_id}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="imdb_intel",
            title=f"IMDb: {name}",
            url=profile_url, snippet=f"IMDb person: {name} ({imdb_id})",
            evidence="api_response", tier=1,
            data={"class": "account", "platform": "imdb", "value": h,
                  "url": profile_url, "display_name": name, "imdb_id": imdb_id},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. letterboxd_intel
# ---------------------------------------------------------------------------
async def letterboxd_intel(client: Client, seed: str) -> ModuleResult:
    """Letterboxd film critic profile."""
    h = _h(seed)
    url = f"https://letterboxd.com/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Letterboxd")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="letterboxd_intel",
            title=f"Letterboxd: {og}",
            url=url, snippet=f"Letterboxd film critic: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "letterboxd", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. icheckmovies_intel
# ---------------------------------------------------------------------------
async def icheckmovies_intel(client: Client, seed: str) -> ModuleResult:
    """iCheckMovies film tracker profile."""
    h = _h(seed)
    url = f"https://www.icheckmovies.com/profiles/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="icheckmovies_intel",
            title=f"iCheckMovies: {og}",
            url=url, snippet=f"iCheckMovies film tracker: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "icheckmovies", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. filmaffinity_intel
# ---------------------------------------------------------------------------
async def filmaffinity_intel(client: Client, seed: str) -> ModuleResult:
    """FilmAffinity movie rating profile."""
    h = _h(seed)
    url = f"https://www.filmaffinity.com/en/userratings.php?user_id={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="filmaffinity_intel",
            title=f"FilmAffinity: {og}",
            url=url, snippet=f"FilmAffinity movie ratings: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "filmaffinity", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. trakt_tv_intel
# ---------------------------------------------------------------------------
async def trakt_tv_intel(client: Client, seed: str) -> ModuleResult:
    """Trakt.tv TV/movie tracker profile."""
    h = _h(seed)
    url = f"https://trakt.tv/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Trakt")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="trakt_tv_intel",
            title=f"Trakt.tv: {og}",
            url=url, snippet=f"Trakt.tv TV/movie tracker: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "trakt_tv", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. simkl_intel
# ---------------------------------------------------------------------------
async def simkl_intel(client: Client, seed: str) -> ModuleResult:
    """Simkl anime/TV tracker profile."""
    h = _h(seed)
    url = f"https://simkl.com/members/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="simkl_intel",
            title=f"Simkl: {og}",
            url=url, snippet=f"Simkl anime/TV tracker: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "simkl", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. animeplanet_intel
# ---------------------------------------------------------------------------
async def animeplanet_intel(client: Client, seed: str) -> ModuleResult:
    """Anime-Planet anime/manga tracker profile."""
    h = _h(seed)
    url = f"https://www.anime-planet.com/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Anime-Planet")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="animeplanet_intel",
            title=f"Anime-Planet: {og}",
            url=url, snippet=f"Anime-Planet user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "animeplanet", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. myanimelist_intel
# ---------------------------------------------------------------------------
async def myanimelist_intel(client: Client, seed: str) -> ModuleResult:
    """MyAnimeList member profile."""
    h = _h(seed)
    url = f"https://myanimelist.net/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - MyAnimeList")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="myanimelist_intel",
            title=f"MyAnimeList: {og}",
            url=url, snippet=f"MyAnimeList member: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "myanimelist", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. anilist_intel
# ---------------------------------------------------------------------------
async def anilist_intel(client: Client, seed: str) -> ModuleResult:
    """AniList user profile via GraphQL API."""
    h = _h(seed)
    query = f'{{User(name:"{h}"){{name siteUrl statistics{{anime{{count}}manga{{count}}}}}}}}'
    try:
        r = await client.post_json("https://graphql.anilist.co", {"query": query})
        if r.status_code != 200:
            return ModuleResult()
        d = r.json()
        user = d.get("data", {}).get("User", {})
        name = user.get("name")
        site_url = user.get("siteUrl", f"https://anilist.co/user/{h}")
        if not name:
            return ModuleResult()
        stats = user.get("statistics", {})
        anime_count = stats.get("anime", {}).get("count", 0)
        manga_count = stats.get("manga", {}).get("count", 0)
        return ModuleResult(findings=[Finding(
            kind="account", source="anilist_intel",
            title=f"AniList: {name}",
            url=site_url, snippet=f"AniList: {name} (anime={anime_count}, manga={manga_count})",
            evidence="api_response", tier=1,
            data={"class": "account", "platform": "anilist", "value": h,
                  "url": site_url, "display_name": name,
                  "anime_count": anime_count, "manga_count": manga_count},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. anidb_intel
# ---------------------------------------------------------------------------
async def anidb_intel(client: Client, seed: str) -> ModuleResult:
    """AniDB anime database user profile."""
    h = _h(seed)
    url = f"https://anidb.net/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="anidb_intel",
            title=f"AniDB: {og}",
            url=url, snippet=f"AniDB anime database user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "anidb", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. kitsu_intel
# ---------------------------------------------------------------------------
async def kitsu_intel(client: Client, seed: str) -> ModuleResult:
    """Kitsu anime social profile."""
    h = _h(seed)
    url = f"https://kitsu.io/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Kitsu")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kitsu_intel",
            title=f"Kitsu: {og}",
            url=url, snippet=f"Kitsu anime social: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "kitsu", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. criticker_intel
# ---------------------------------------------------------------------------
async def criticker_intel(client: Client, seed: str) -> ModuleResult:
    """Criticker film critic profile."""
    h = _h(seed)
    url = f"https://www.criticker.com/profile/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="criticker_intel",
            title=f"Criticker: {og}",
            url=url, snippet=f"Criticker film critic: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "criticker", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. metacritic_intel
# ---------------------------------------------------------------------------
async def metacritic_intel(client: Client, seed: str) -> ModuleResult:
    """Metacritic critic/user profile."""
    h = _h(seed)
    url = f"https://www.metacritic.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="metacritic_intel",
            title=f"Metacritic: {og}",
            url=url, snippet=f"Metacritic user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "metacritic", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. rotten_tomatoes_intel
# ---------------------------------------------------------------------------
async def rotten_tomatoes_intel(client: Client, seed: str) -> ModuleResult:
    """Rotten Tomatoes critic/user profile."""
    h = _h(seed)
    url = f"https://www.rottentomatoes.com/profiles/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rotten_tomatoes_intel",
            title=f"Rotten Tomatoes: {og}",
            url=url, snippet=f"Rotten Tomatoes critic: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "rotten_tomatoes", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. fandango_intel
# ---------------------------------------------------------------------------
async def fandango_intel(client: Client, seed: str) -> ModuleResult:
    """Fandango moviegoer profile."""
    h = _h(seed)
    url = f"https://www.fandango.com/account/member/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="fandango_intel",
            title=f"Fandango: {og}",
            url=url, snippet=f"Fandango moviegoer: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "fandango", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()
