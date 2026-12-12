"""Fitness and health platform arms — Strava athlete, Garmin Connect, MapMyRun, AllTrails,
Wikiloc, Polar Steps.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_OG_TITLE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', re.I)
_OG_TITLE2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', re.I)


def _og(text: str) -> str:
    m = _OG_TITLE.search(text) or _OG_TITLE2.search(text)
    return m.group(1).strip() if m else ""


async def strava_athlete(client: Client, seed: str) -> ModuleResult:
    """Strava athlete profile — 200 vs 404 + og:title."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="strava_athlete: no handle")

    url = f"https://www.strava.com/athletes/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Strava", " - Strava"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="strava_athlete",
            title=f"Strava: {handle}",
            url=url,
            snippet=f"Strava athlete profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "strava_athlete",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def garmin_connect(client: Client, seed: str) -> ModuleResult:
    """Garmin Connect public profile — 200 vs 404 check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="garmin_connect: no handle")

    url = f"https://connect.garmin.com/modern/profile/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        # Garmin Connect SPA — check for handle in body
        if handle.lower() not in r.text.lower():
            return ModuleResult()
        title = _og(r.text)
        if not title:
            title = handle
        for suffix in [" | Garmin Connect", " - Garmin Connect"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        return ModuleResult(findings=[Finding(
            kind="account", source="garmin_connect",
            title=f"Garmin Connect: {handle}",
            url=url,
            snippet=f"Garmin Connect fitness profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "garmin_connect",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def mapmyrun(client: Client, seed: str) -> ModuleResult:
    """MapMyRun (Under Armour) profile — 200 + og:title."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="mapmyrun: no handle")

    url = f"https://www.mapmyrun.com/profile/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | MapMyRun", " - MapMyRun", " | Under Armour"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mapmyrun",
            title=f"MapMyRun: {handle}",
            url=url,
            snippet=f"MapMyRun fitness profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mapmyrun",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def alltrails(client: Client, seed: str) -> ModuleResult:
    """AllTrails member profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="alltrails: no handle")

    url = f"https://www.alltrails.com/members/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | AllTrails", " - AllTrails"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="alltrails",
            title=f"AllTrails: {handle}",
            url=url,
            snippet=f"AllTrails hiking profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "alltrails",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def polarsteps(client: Client, seed: str) -> ModuleResult:
    """Polarsteps travel tracking profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="polarsteps: no handle")

    url = f"https://www.polarsteps.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Polarsteps", " - Polarsteps", "'s trips on Polarsteps"]:
            if suffix in title:
                title = title.replace(suffix, "").strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="polarsteps",
            title=f"Polarsteps: {handle}",
            url=url,
            snippet=f"Polarsteps travel journal: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "polarsteps",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def wikiloc(client: Client, seed: str) -> ModuleResult:
    """Wikiloc outdoor trails user profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="wikiloc: no handle")

    url = f"https://www.wikiloc.com/wikiloc/user.do?id=0&nickname={handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Wikiloc", " - Wikiloc"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="wikiloc",
            title=f"Wikiloc: {handle}",
            url=url,
            snippet=f"Wikiloc trails profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wikiloc",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def couchsurfing(client: Client, seed: str) -> ModuleResult:
    """Couchsurfing traveler profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="couchsurfing: no handle")

    url = f"https://www.couchsurfing.com/people/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Couchsurfing", " - Couchsurfing"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="couchsurfing",
            title=f"Couchsurfing: {handle}",
            url=url,
            snippet=f"Couchsurfing traveler profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "couchsurfing",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
