"""Specialist platform checks — competitive programming, design, startup, academic.

Each platform targets a specific professional niche:
  - Codeforces, LeetCode: competitive programming (CS students/engineers)
  - Behance, Dribbble: design portfolio (designers/UX)
  - Crunchbase: startup founder/investor data
  - AngelList/Wellfound: startup job/founder profiles
  - Quora: Q&A expertise and interests
  - Strava: fitness (public runs reveal location/home)
  - Figma: design community profiles
  - Replit: code hosting
  - CodePen: front-end dev
  - ProductHunt: maker community
"""
from __future__ import annotations

import asyncio
import re
from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult

_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
_CONCURRENCY = 8
_TIMEOUT = 8.0


class _Platform:
    def __init__(self, name: str, url_tpl: str, not_found: list[str],
                 found_check: str = "", field: str = "account"):
        self.name = name
        self.url_tpl = url_tpl            # {handle} placeholder
        self.not_found = not_found
        self.found_check = found_check    # optional string that must be in body
        self.field = field


_PLATFORMS: list[_Platform] = [
    _Platform("Codeforces", "https://codeforces.com/profile/{handle}",
              ["not found", "No such user", "404"], "codeforces.com/profile/{handle}"),
    _Platform("LeetCode", "https://leetcode.com/{handle}/",
              ["page not found", "404", "doesn't exist"], "leetcode.com/{handle}"),
    _Platform("HackerRank", "https://www.hackerrank.com/{handle}",
              ["not found", "doesn't exist", "404"]),
    _Platform("Behance", "https://www.behance.net/{handle}",
              ["page not found", "404", "doesn't exist"]),
    _Platform("Dribbble", "https://dribbble.com/{handle}",
              ["Oops! That page can't be found", "404"]),
    _Platform("Replit", "https://replit.com/@{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("CodePen", "https://codepen.io/{handle}",
              ["User not found", "404"]),
    _Platform("Figma", "https://www.figma.com/@{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("ProductHunt", "https://www.producthunt.com/@{handle}",
              ["not found", "404"]),
    _Platform("Crunchbase", "https://www.crunchbase.com/person/{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("Strava", "https://www.strava.com/athletes/{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("Quora", "https://www.quora.com/profile/{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("Academia", "https://independent.academia.edu/{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("ResearchGate", "https://www.researchgate.net/profile/{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("HackerEarth", "https://www.hackerearth.com/@{handle}/",
              ["not found", "404"]),
    _Platform("AtCoder", "https://atcoder.jp/users/{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("Topcoder", "https://www.topcoder.com/members/{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("GoodReads", "https://www.goodreads.com/{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("LastFm", "https://www.last.fm/user/{handle}",
              ["User not found", "404"]),
    _Platform("SoundCloud", "https://soundcloud.com/{handle}",
              ["not found", "404", "We can't find that user"]),
    _Platform("Bandcamp", "https://bandcamp.com/{handle}",
              ["Sorry, that something isn't here"]),
    _Platform("Patreon", "https://www.patreon.com/{handle}",
              ["not found", "404", "page can't be found"]),
    _Platform("Kickstarter", "https://www.kickstarter.com/profile/{handle}",
              ["not found", "404"]),
    _Platform("Etsy", "https://www.etsy.com/people/{handle}",
              ["not found", "404"]),
    _Platform("Instructables", "https://www.instructables.com/member/{handle}/",
              ["not found", "404"]),
    _Platform("VK", "https://vk.com/{handle}",
              ["This page does not exist", "404"]),
    _Platform("Ask.fm", "https://ask.fm/{handle}",
              ["This user does not exist", "404"]),
    _Platform("Gumroad", "https://app.gumroad.com/{handle}",
              ["not found", "404", "doesn't exist"]),
    _Platform("Substack", "https://{handle}.substack.com",
              ["not found", "404", "doesn't exist"]),
    _Platform("HuggingFace", "https://huggingface.co/{handle}",
              ["not found", "404", "user not found"]),
    _Platform("Colab", "https://colab.research.google.com/drive/u/0/",
              ["not found"], ""),  # skip — needs auth
]

# Filter out ones needing auth
_ACTIVE_PLATFORMS = [p for p in _PLATFORMS
                     if p.name not in ("Colab",)]


async def _check_one(client: Client, plat: _Platform, handle: str) -> Finding | None:
    url = plat.url_tpl.format(handle=handle)
    try:
        resp = await client.get(url, headers={"User-Agent": _UA}, timeout=_TIMEOUT,
                                allow_redirects=True)
    except Exception:
        return None
    if resp.status_code not in (200, 203):
        return None
    try:
        body = resp.text
    except Exception:
        return None
    body_low = body.lower()
    for nf in plat.not_found:
        if nf.lower() in body_low:
            return None
    # optional presence check
    if plat.found_check:
        check = plat.found_check.format(handle=handle.lower())
        if check not in body_low:
            return None
    # basic sanity
    if handle.lower() not in body_low:
        return None
    return Finding(
        kind="account",
        source=plat.name,
        title=plat.name + ": " + handle,
        url=url,
        snippet="profile found on " + plat.name,
        evidence="handle_only",
        tier=2,
        data={"platform": plat.name, "class": "account", "value": handle,
              "from": "specialist_platforms"},
    )


async def specialist_sweep(client: Client, seed: str) -> ModuleResult:
    """Check 29 specialist platforms for the handle."""
    handle = (seed.split("@")[0] if "@" in seed else seed).strip().lstrip("@")
    if len(handle) < 2:
        return ModuleResult(skipped="specialist_platforms: handle too short")

    sem = asyncio.Semaphore(_CONCURRENCY)
    findings: list[Finding] = []

    async def _run(plat: _Platform) -> None:
        async with sem:
            try:
                f = await _check_one(client, plat, handle)
                if f:
                    findings.append(f)
            except Exception:
                pass

    await asyncio.gather(*[_run(p) for p in _ACTIVE_PLATFORMS])
    return ModuleResult(findings=findings)
