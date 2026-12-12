"""Fitness and sports platform arms — Strava, AllTrails, Garmin, running apps.

All passive: fetches public profile pages or public APIs only.
No login, no session cookies, no form submissions.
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
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def strava_deep(client: Client, seed: str) -> ModuleResult:
    try:
        """Strava athlete profile lookup."""
        h = _h(seed)
        url = f"https://www.strava.com/athletes/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Strava", " on Strava")
        if not title or title.lower() in ("strava", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="strava_deep",
            title=f"Strava: {h}",
            url=url,
            snippet=f"Strava athlete profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "strava", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def alltrails_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AllTrails hiking profile lookup."""
        h = _h(seed)
        url = f"https://www.alltrails.com/members/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | AllTrails", " on AllTrails")
        if not title or title.lower() in ("alltrails", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="alltrails_intel",
            title=f"AllTrails: {h}",
            url=url,
            snippet=f"AllTrails hiking profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "alltrails", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def mapmyrun_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """MapMyRun fitness profile lookup."""
        h = _h(seed)
        url = f"https://www.mapmyrun.com/profile/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | MapMyRun", " on MapMyRun")
        if not title or title.lower() in ("mapmyrun", "under armour", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mapmyrun_intel",
            title=f"MapMyRun: {h}",
            url=url,
            snippet=f"MapMyRun fitness profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mapmyrun", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def komoot_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Komoot outdoor adventure profile lookup."""
        h = _h(seed)
        url = f"https://www.komoot.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Komoot", " on Komoot")
        if not title or title.lower() in ("komoot", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="komoot_intel",
            title=f"Komoot: {h}",
            url=url,
            snippet=f"Komoot outdoor profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "komoot", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def cycling_analytics_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Cycling Analytics athlete profile."""
        h = _h(seed)
        url = f"https://www.cyclinganalytics.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Cycling Analytics", " - Cycling Analytics")
        if not title or title.lower() in ("cycling analytics", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="cycling_analytics_intel",
            title=f"CyclingAnalytics: {h}",
            url=url,
            snippet=f"Cycling analytics profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "cycling_analytics", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def runkeeper_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Runkeeper running profile lookup."""
        h = _h(seed)
        url = f"https://runkeeper.com/user/{h}/profile"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "'s Profile - RunKeeper", " - RunKeeper")
        if not title or title.lower() in ("runkeeper", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="runkeeper_intel",
            title=f"Runkeeper: {h}",
            url=url,
            snippet=f"Runkeeper running profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "runkeeper", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def chess_deep_lookup(client: Client, seed: str) -> ModuleResult:
    try:
        """Chess.com detailed profile via API."""
        h = _h(seed)
        r = await client.get(
            f"https://api.chess.com/pub/player/{h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if str(d.get("username", "")).lower() != h.lower():
            return ModuleResult()
        url = d.get("url") or f"https://www.chess.com/member/{h}"
        name = d.get("name") or h
        title_rank = d.get("title", "")
        country = d.get("country", "").split("/")[-1] if d.get("country") else ""
        snippet = f"Chess.com: {name}"
        if title_rank:
            snippet += f" ({title_rank})"
        if country:
            snippet += f" from {country}"
        return ModuleResult(findings=[Finding(
            kind="account", source="chess_deep_lookup",
            title=f"Chess.com: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "chess_com", "value": h,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else "",
                  "country": country},
        )])
    except Exception:
        return ModuleResult()

async def fide_chess_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """FIDE chess federation — official world chess rating lookup."""
        h = _h(seed)
        # FIDE doesn't have username lookup; try if handle could be a FIDE ID (numeric)
        if not re.match(r"^\d{7,10}$", h):
            return ModuleResult(skipped="fide_chess_intel: needs numeric FIDE ID")
        r = await client.get(
            f"https://ratings.fide.com/profile/{h}",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " - FIDE Chess Profile", " | FIDE")
        if not title or title.lower() in ("fide", ""):
            return ModuleResult()
        url = f"https://ratings.fide.com/profile/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="fide_chess_intel",
            title=f"FIDE: {h}",
            url=url,
            snippet=f"FIDE chess rating profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "fide", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

