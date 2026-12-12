"""Mega account checker - check 40+ platforms in parallel, extract real names from og:title."""

from __future__ import annotations

import asyncio
import re

from ..http import Client
from ..models import Finding, ModuleResult

# (name, url_template, og_title_pattern)
PLATFORMS = [
    ("Keybase", "https://keybase.io/{handle}", r"(.+?) on Keybase"),
    ("About.me", "https://about.me/{handle}", r"(.+?) \| About\.me"),
    ("Gravatar", "https://en.gravatar.com/{handle}", r"(.+?)\s*[\|–-]"),
    ("Tumblr", "https://{handle}.tumblr.com/", r"(.+?) \|"),
    ("WordPress", "https://{handle}.wordpress.com/", r"(.+?) [-–]"),
    ("Blogger", "https://{handle}.blogspot.com/", None),
    ("CodePen", "https://codepen.io/{handle}", r"(.+?) on CodePen"),
    ("JSFiddle", "https://jsfiddle.net/user/{handle}/", None),
    ("Patreon", "https://www.patreon.com/{handle}", r"(.+?) \|"),
    ("Ko-fi", "https://ko-fi.com/{handle}", r"Ko-fi page for (.+)"),
    ("BuyMeACoffee", "https://www.buymeacoffee.com/{handle}", r"Buy (.+?) a Coffee"),
    ("Linktree", "https://linktr.ee/{handle}", r"(.+?) \| Linktree"),
    ("Carrd", "https://{handle}.carrd.co/", None),
    ("Campsite", "https://campsite.bio/{handle}", r"(.+?) – Campsite"),
    ("Contra", "https://contra.com/{handle}", r"(.+?) \| Contra"),
    ("Toptal", "https://www.toptal.com/resume/{handle}", r"(.+?) \| Toptal"),
    ("Muck Rack", "https://muckrack.com/{handle}", r"(.+?) \| Muck Rack"),
    ("Speaker Deck", "https://speakerdeck.com/{handle}", r"(.+?) ·"),
    ("Lanyrd", "https://lanyrd.com/profile/{handle}/", r"(.+?) \|"),
    ("ORCID", "https://orcid.org/{handle}", None),
    ("Academia.edu", "https://{handle}.academia.edu/", r"(.+?) \|"),
    ("ResearchGate", "https://www.researchgate.net/profile/{handle}", r"(.+?) \| Research"),
    ("500px", "https://500px.com/p/{handle}", r"(.+?) \|"),
    ("Unsplash", "https://unsplash.com/@{handle}", r"Photos by (.+?) \|"),
    ("Dribbble", "https://dribbble.com/{handle}", r"(.+?) on Dribbble"),
    ("ArtStation", "https://www.artstation.com/{handle}", r"(.+?) \|"),
    ("DeviantArt", "https://www.deviantart.com/{handle}", r"(.+?)'s"),
    ("Mixcloud", "https://www.mixcloud.com/{handle}/", r"(.+?) \|"),
    ("Last.fm", "https://www.last.fm/user/{handle}", r"(.+?)'s"),
    ("Bandcamp", "https://{handle}.bandcamp.com/", r"(.+?) \|"),
    ("Genius", "https://genius.com/{handle}", None),
    ("Wattpad", "https://www.wattpad.com/user/{handle}", r"(.+?) – Wattpad"),
    ("Goodreads", "https://www.goodreads.com/{handle}", r"(.+?)'s"),
    ("Trakt", "https://trakt.tv/users/{handle}", r"(.+?)'s"),
    ("IMDb", "https://www.imdb.com/user/{handle}/", None),
    ("AllTrails", "https://www.alltrails.com/members/{handle}", r"(.+?)\s*\|"),
    ("Strava", "https://www.strava.com/athletes/{handle}", r"(.+?) \| Strava"),
    ("Fitbit", "https://www.fitbit.com/user/{handle}", None),
    ("Duolingo", "https://www.duolingo.com/profile/{handle}", r"(.+?)'s"),
    ("Codecademy", "https://www.codecademy.com/profiles/{handle}", r"(.+?)'s Profile"),
]

_OG_TITLE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\'](.*?)["\']', re.I)
_OG_TITLE_ALT = re.compile(r'<meta[^>]+content=["\'](.*?)["\'][^>]+property=["\']og:title["\']', re.I)

_BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
_HEADERS = {"User-Agent": _BROWSER_UA}

# Platform name fragments that indicate a generic page (not a real person's profile)
_GENERIC_PATTERNS = re.compile(
    r"^(sign up|log in|login|register|create|join|home|welcome|page not found|404|error|"
    r"not found|profile|user|account|loading|please wait|javascript|enable js)$",
    re.I
)


def _extract_og_title(html: str) -> str:
    """Extract og:title value from HTML."""
    m = _OG_TITLE.search(html) or _OG_TITLE_ALT.search(html)
    if m:
        return m.group(1).strip()
    return ""


def _extract_name(og_title: str, pattern: str | None, platform_name: str) -> str | None:
    """Try to extract a real person name from og:title using the pattern."""
    if not og_title or not pattern:
        return None
    m = re.search(pattern, og_title, re.I)
    if not m:
        return None
    name = m.group(1).strip()
    # Reject if it looks generic or contains the platform name
    if not name:
        return None
    if _GENERIC_PATTERNS.match(name):
        return None
    if platform_name.lower() in name.lower():
        return None
    # Must have at least 2 chars and not just be the handle placeholder
    if len(name) < 2:
        return None
    return name


async def mega_account_check(client: Client, seed: str) -> ModuleResult:
    """Check 40+ platforms in parallel for a given handle, extract real names from og:title."""
    handle = seed.split("@")[0] if "@" in seed else seed
    handle = handle.strip()
    if not handle:
        return ModuleResult(skipped="no handle")

    findings: list[Finding] = []
    sem = asyncio.Semaphore(10)

    async def check_platform(name: str, url_template: str, pattern: str | None) -> None:
        url = url_template.format(handle=handle)
        async with sem:
            try:
                resp = await client.get(url, headers=_HEADERS)
            except Exception:
                return

            if resp.status_code == 404:
                return
            if resp.status_code != 200:
                return

            # Try to get og:title and extract real name
            real_name: str | None = None
            try:
                html = resp.text if hasattr(resp, "text") else ""
                if html:
                    og_title = _extract_og_title(html)
                    if og_title and pattern:
                        real_name = _extract_name(og_title, pattern, name)
            except Exception:
                pass

            title = f"{name}: {handle}"
            if real_name:
                title += f" — {real_name}"

            snippet = f"Account confirmed on {name}"
            if real_name:
                snippet += f". Name: {real_name}"

            findings.append(Finding(
                kind="account",
                source="mega_account_check",
                title=title,
                url=url,
                snippet=snippet,
                evidence="profile_page",
                tier=2,
                data={
                    "class": "account",
                    "value": f"{name.lower()}:{handle}",
                    "real_name": real_name,
                },
            ))

            # If we got a real name, also emit an identity finding
            if real_name:
                findings.append(Finding(
                    kind="identity",
                    source="mega_account_check",
                    title=f"{name} real name",
                    url=url,
                    snippet=f"og:title={real_name!r}",
                    evidence="profile_page",
                    tier=1,
                    data={"class": "name", "value": real_name},
                ))

    tasks = [check_platform(n, u, p) for n, u, p in PLATFORMS]
    await asyncio.gather(*tasks)

    return ModuleResult(findings=findings)
