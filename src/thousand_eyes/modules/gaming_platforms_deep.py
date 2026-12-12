"""Gaming platforms deep — 15 gaming platform profile checks.

Fetches real profile URLs from gaming platforms by checking og:title on
the profile page. Handles derived from email local-part.
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_OG = re.compile(
    r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
    r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
    re.I
)
_UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og_title(html: str) -> str:
    m = _OG.search(html)
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, suffixes: list) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def faceit_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.faceit.com/en/players/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), [" | FACEIT", " - FACEIT"])
        if not title or title.lower() in ("faceit", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="faceit_intel",
            title=f"FACEIT: {h}",
            url=url, snippet=f"FACEIT gaming profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "faceit", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def speedrun_com_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.speedrun.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), [" - speedrun.com", " | speedrun.com"])
        if not title or title.lower() in ("speedrun.com", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="speedrun_com_intel",
            title=f"Speedrun.com: {h}",
            url=url, snippet=f"Speedrun.com profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "speedrun_com", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def itch_io_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.itch.io/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), [" - itch.io", " by " + h])
        if not title or title.lower() in ("itch.io", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="itch_io_intel",
            title=f"itch.io: {h}",
            url=url, snippet=f"itch.io creator page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "itch_io", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def backloggd_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.backloggd.com/u/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), [" - Backloggd", " | Backloggd"])
        if not title or title.lower() in ("backloggd", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="backloggd_intel",
            title=f"Backloggd: {h}",
            url=url, snippet=f"Backloggd game library: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "backloggd", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def psnprofiles_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://psnprofiles.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), ["'s Profile - PSNProfiles", " - PSNProfiles"])
        if not title or title.lower() in ("psnprofiles.com", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="psnprofiles_intel",
            title=f"PSNProfiles: {h}",
            url=url, snippet=f"PlayStation Network profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "psnprofiles", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def retroachievements_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://retroachievements.org/API/API_GetUserProfile.php?z={h}&y=&u={h}"
        r = await client.get(url, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("User") or str(d.get("User", "")).lower() != h.lower():
            return ModuleResult()
        profile_url = f"https://retroachievements.org/user/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="retroachievements_intel",
            title=f"RetroAchievements: {h}",
            url=profile_url,
            snippet=f"RetroAchievements: {d.get('RichPresenceMsg', 'retro gamer')}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "retroachievements", "value": h,
                  "url": profile_url},
        )])
    except Exception:
        return ModuleResult()

async def myanimelist_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://myanimelist.net/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), ["'s Profile - MyAnimeList.net", " - MyAnimeList.net"])
        if not title or title.lower() in ("myanimelist.net", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="myanimelist_intel",
            title=f"MyAnimeList: {h}",
            url=url, snippet=f"MyAnimeList anime profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "myanimelist", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def letterboxd_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://letterboxd.com/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), ["'s films • Letterboxd", " • Letterboxd"])
        if not title or title.lower() in ("letterboxd", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="letterboxd_intel",
            title=f"Letterboxd: {h}",
            url=url, snippet=f"Letterboxd film diary: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "letterboxd", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def trakt_tv_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://trakt.tv/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), ["'s Profile | Trakt", " | Trakt"])
        if not title or title.lower() in ("trakt.tv", "trakt", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="trakt_tv_intel",
            title=f"Trakt.tv: {h}",
            url=url, snippet=f"Trakt.tv watch history: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "trakt_tv", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def goodreads_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        # Goodreads has user pages at goodreads.com/user/show/handle (old) or goodreads.com/handle
        url = f"https://www.goodreads.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), [" | Goodreads", " (Goodreads Author)"])
        if not title or title.lower() in ("goodreads", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="goodreads_intel",
            title=f"Goodreads: {h}",
            url=url, snippet=f"Goodreads reader profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "goodreads", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def producthunt_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.producthunt.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), [" | Product Hunt", " - Product Hunt"])
        if not title or title.lower() in ("product hunt", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="producthunt_intel",
            title=f"Product Hunt: @{h}",
            url=url, snippet=f"Product Hunt profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "producthunt", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def indiehackers_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.indiehackers.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), [" - Indie Hackers", " | Indie Hackers"])
        if not title or title.lower() in ("indie hackers", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="indiehackers_intel",
            title=f"Indie Hackers: {h}",
            url=url, snippet=f"Indie Hackers maker profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "indiehackers", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def wellfound_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://wellfound.com/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og_title(r.text), [" | Wellfound", " - Wellfound", " (AngelList)"])
        if not title or title.lower() in ("wellfound", "angellist", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="wellfound_intel",
            title=f"Wellfound: {h}",
            url=url, snippet=f"Wellfound (AngelList) startup profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wellfound", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

