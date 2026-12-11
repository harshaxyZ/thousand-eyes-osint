"""WhatsMyName sweep - the backbone of "where does this handle exist".

Reads the community-maintained dataset (WebBreacher/WhatsMyName, CC-BY-SA 4.0)
and tests a handle against each site using that site's own definition of a hit:
status code == e_code AND the response body contains e_string and not m_string.

Being dataset-driven is the point: the rules live in one JSON the community
maintains, not in code that goes stale in this repo.
"""

from __future__ import annotations

import json
import os
import random
from typing import Any

from ..http import Client, describe
from ..models import Finding, ModuleResult, sweep_deadline, report_sweep_progress

DATA_URL = "https://raw.githubusercontent.com/WebBreacher/WhatsMyName/main/wmn-data.json"
CACHE = os.path.join(os.path.expanduser("~"), ".thousand-eyes", "wmn-data.json")
# 0 = use the whole usable dataset (capped at MAX_SITES); an explicit TE_WMN_LIMIT still wins.
DEFAULT_LIMIT = int(os.environ.get("TE_WMN_LIMIT", "0"))
MAX_SITES = int(os.environ.get("TE_WMN_MAX", "7000"))
# self-imposed wall clock so a full sweep cannot overrun the engine per-module budget
SWEEP_SECONDS = float(os.environ.get("TE_WMN_SECONDS", "360"))
CONCURRENCY = int(os.environ.get("TE_WMN_CONC", "80"))


def _effective_cap(usable: int) -> int:
    """How many sites a sweep actually probes: an explicit TE_WMN_LIMIT wins;
    otherwise the whole usable dataset, capped at MAX_SITES."""
    cap = DEFAULT_LIMIT if DEFAULT_LIMIT > 0 else MAX_SITES
    return max(0, min(usable, cap))


async def _load(client: Client) -> list:
    if os.path.exists(CACHE):
        try:
            with open(CACHE, encoding="utf-8") as fh:
                return json.load(fh).get("sites") or []
        except Exception:
            pass
    try:
        resp = await client.get(DATA_URL, timeout=40.0)
        if resp.status_code != 200:
            return []
        data = resp.json()
    except Exception:
        return []
    try:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        with open(CACHE, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
    except Exception:
        pass
    return data.get("sites") or []


def _url(site: dict, handle: str) -> str:
    uri = str(site.get("uri_check") or "")
    return uri.replace("{account}", handle).replace("%s", handle)


async def sweep(client: Client, seed: str) -> ModuleResult:
    handle = seed.split("@")[0] if "@" in seed else seed
    if not handle or len(handle) < 3:
        return ModuleResult(skipped="wmn: handle too short to sweep")
    sites = await _load(client)
    if not sites:
        return ModuleResult(error="wmn: dataset unavailable (fetch or cache failed)")

    # Priority order: the sites a real person is most likely to have, then the
    # rest. Random sampling misses the important ones (it missed Dribbble).
    PRIORITY = ("github", "gitlab", "reddit", "instagram", "twitter", "x.com", "tiktok",
                "pinterest", "steam", "spotify", "soundcloud", "medium", "tumblr",
                "youtube", "twitch", "keybase", "dribbble", "behance", "deviantart",
                "artstation", "last.fm", "goodreads", "letterboxd", "flickr", "vsco",
                "quora", "stackoverflow", "hackernews", "dev.to", "dockerhub",
                "wattpad", "chess.com", "lichess", "duolingo", "strava", "untappd",
                "codecademy", "khanacademy", "replit", "pastebin", "wordpress")

    def rank(site):
        name = str(site.get("name") or "").lower()
        for i, key in enumerate(PRIORITY):
            if key in name:
                return i
        return len(PRIORITY)

    sites = [s for s in sites if s.get("uri_check") and s.get("e_string")]
    sites.sort(key=rank)
    sites = sites[:_effective_cap(len(sites))]

    import asyncio
    import time as _time

    out: list[Finding] = []
    checked = 0
    found = 0
    deadline = sweep_deadline(SWEEP_SECONDS)
    sem = asyncio.Semaphore(CONCURRENCY)
    total_sites = len(sites)
    report_sweep_progress("wmn", 0, 0, total_sites)

    async def probe(site):
        nonlocal checked, found
        if _time.time() > deadline:
            return None
        url = _url(site, handle)
        if not url.startswith("http"):
            return None
        async with sem:
            try:
                resp = await client.get(url, cache=False, timeout=7.0)
            except Exception:
                checked += 1
                report_sweep_progress("wmn", 1, 0)
                return None
            checked += 1
            body = resp.text or ""
            if resp.status_code != int(site.get("e_code", 200)):
                report_sweep_progress("wmn", 1, 0)
                return None
            e_string = str(site.get("e_string") or "")
            m_string = str(site.get("m_string") or "")
            if e_string and e_string not in body:
                report_sweep_progress("wmn", 1, 0)
                return None
            if m_string and m_string in body:
                report_sweep_progress("wmn", 1, 0)
                return None
            name = str(site.get("name") or "site")
            # Resolve profile URL
            try:
                from .platform_urls import resolve as _resolve
                profile_url = _resolve(name, handle) or url
            except Exception:
                profile_url = url
            found += 1
            report_sweep_progress("wmn", 1, 1)
            return Finding(
                kind="account", source="wmn", title=name + ": " + handle,
                url=profile_url,
                snippet="e_code=" + str(site.get("e_code")) + " e_string=" + e_string[:60],
                evidence="body_named", tier=2,
                data={"platform": name, "handle": handle,
                      "category": str(site.get("cat") or ""), "constellation": ["wmn"]})

    results = await asyncio.gather(*(probe(s) for s in sites), return_exceptions=True)
    for r in results:
        if isinstance(r, Finding):
            out.append(r)
    report_sweep_progress("wmn", 0, 0, total_sites, done=True)
    return ModuleResult(findings=out, checked=max(checked, 1))
