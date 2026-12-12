"""Fitness and sport tracking platform intelligence.

Covers performance-focused running, cycling, and fitness-tracking platforms
distinct from sports analytics: RunKeeper, MapMyFitness, Nike Run Club,
Adidas Running (Runtastic), Garmin Connect deep, Polar Flow, Wahoo,
Sports Tracker, Endomondo, Fitbit deep, WHOOP, Oura Ring, Eight Sleep,
Noom, and MyFitnessPal deep.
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


async def runkeeper_intel(client: Client, seed: str) -> ModuleResult:
    """RunKeeper (Asics) running profile: og:title + activity count."""
    h = _h(seed)
    url = f"https://runkeeper.com/user/{h}/profile"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | RunKeeper")
        if not title:
            return ModuleResult()
        snippet = f"RunKeeper: {title}"
        run_m = re.search(r'([\d,]+)\s+(?:Total\s+)?Runs?', r.text, re.I)
        if run_m:
            snippet += f" — {run_m.group(1)} runs"
        return ModuleResult(findings=[Finding(
            kind="account", source="runkeeper_intel",
            title=f"RunKeeper: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "runkeeper", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def mapmyfitness_intel(client: Client, seed: str) -> ModuleResult:
    """MapMyFitness / MapMyRun profile: og:title."""
    h = _h(seed)
    url = f"https://www.mapmyfitness.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | MapMyFitness")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mapmyfitness_intel",
            title=f"MapMyFitness: {title}",
            url=url, snippet=f"MapMyFitness profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mapmyfitness", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def nike_run_club_intel(client: Client, seed: str) -> ModuleResult:
    """Nike Run Club member profile."""
    h = _h(seed)
    url = f"https://www.nike.com/member/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Nike")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="nike_run_club_intel",
            title=f"Nike Run Club: {title}",
            url=url, snippet=f"Nike Run Club member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "nike_run_club", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def adidas_running_intel(client: Client, seed: str) -> ModuleResult:
    """Adidas Running / Runtastic user profile."""
    h = _h(seed)
    url = f"https://www.runtastic.com/en/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Runtastic")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="adidas_running_intel",
            title=f"Runtastic: {title}",
            url=url, snippet=f"Adidas Running/Runtastic profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "runtastic", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def garmin_connect_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Garmin Connect athlete profile (deep check)."""
    h = _h(seed)
    url = f"https://connect.garmin.com/modern/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Garmin Connect")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="garmin_connect_deep_intel",
            title=f"Garmin Connect: {title}",
            url=url, snippet=f"Garmin Connect athlete: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "garmin_connect", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def polar_flow_intel(client: Client, seed: str) -> ModuleResult:
    """Polar Flow training log profile."""
    h = _h(seed)
    url = f"https://flow.polar.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Polar Flow")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="polar_flow_intel",
            title=f"Polar Flow: {title}",
            url=url, snippet=f"Polar Flow training profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "polar_flow", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def wahoo_intel(client: Client, seed: str) -> ModuleResult:
    """Wahoo fitness profile."""
    h = _h(seed)
    url = f"https://www.wahoofitness.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Wahoo Fitness")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="wahoo_intel",
            title=f"Wahoo Fitness: {title}",
            url=url, snippet=f"Wahoo fitness profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wahoo", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def sports_tracker_intel(client: Client, seed: str) -> ModuleResult:
    """Sports Tracker activity profile."""
    h = _h(seed)
    url = f"https://www.sports-tracker.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Sports Tracker")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="sports_tracker_intel",
            title=f"Sports Tracker: {title}",
            url=url, snippet=f"Sports Tracker user: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "sports_tracker", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def endomondo_intel(client: Client, seed: str) -> ModuleResult:
    """Endomondo workout profile."""
    h = _h(seed)
    url = f"https://www.endomondo.com/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Endomondo")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="endomondo_intel",
            title=f"Endomondo: {title}",
            url=url, snippet=f"Endomondo user profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "endomondo", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def fitbit_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Fitbit user profile (deep check)."""
    h = _h(seed)
    url = f"https://www.fitbit.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Fitbit")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="fitbit_deep_intel",
            title=f"Fitbit: {title}",
            url=url, snippet=f"Fitbit user profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "fitbit", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def whoop_intel(client: Client, seed: str) -> ModuleResult:
    """WHOOP performance profile."""
    h = _h(seed)
    url = f"https://www.whoop.com/us/en/thelocker/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | WHOOP")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="whoop_intel",
            title=f"WHOOP: {title}",
            url=url, snippet=f"WHOOP performance profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "whoop", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def oura_ring_intel(client: Client, seed: str) -> ModuleResult:
    """Oura Ring cloud user profile."""
    h = _h(seed)
    url = f"https://cloud.ouraring.com/user/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Oura Ring")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="oura_ring_intel",
            title=f"Oura Ring: {title}",
            url=url, snippet=f"Oura Ring user profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "oura_ring", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def eight_sleep_intel(client: Client, seed: str) -> ModuleResult:
    """Eight Sleep smart mattress app profile."""
    h = _h(seed)
    url = f"https://app.eightsleep.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Eight Sleep")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="eight_sleep_intel",
            title=f"Eight Sleep: {title}",
            url=url, snippet=f"Eight Sleep profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "eight_sleep", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def noom_intel(client: Client, seed: str) -> ModuleResult:
    """Noom weight loss program account profile."""
    h = _h(seed)
    url = f"https://www.noom.com/account/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Noom")
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="noom_intel",
            title=f"Noom: {title}",
            url=url, snippet=f"Noom account profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "noom", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()


async def myfitnesspal_deep_intel(client: Client, seed: str) -> ModuleResult:
    """MyFitnessPal user profile: og:title + diary entries."""
    h = _h(seed)
    url = f"https://www.myfitnesspal.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | MyFitnessPal")
        if not title:
            return ModuleResult()
        snippet = f"MyFitnessPal: {title}"
        diary_m = re.search(r'([\d,]+)\s+(?:diary|log)\s+entries?', r.text, re.I)
        if diary_m:
            snippet += f" — {diary_m.group(1)} diary entries"
        return ModuleResult(findings=[Finding(
            kind="account", source="myfitnesspal_deep_intel",
            title=f"MyFitnessPal: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "myfitnesspal", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
