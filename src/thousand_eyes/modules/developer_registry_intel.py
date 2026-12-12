"""Developer registry arms — package registries and coding platforms.

Checks developer package registries and coding challenge platforms for profiles.
Uses JSON APIs where available (more reliable than HTML scraping).
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
_UA_HTML = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


async def crates_io_deep(client: Client, seed: str) -> ModuleResult:
    try:
        """Rust crates.io package author check."""
        h = _h(seed)
        r = await client.get(f"https://crates.io/api/v1/users/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        d = (r.json() or {}).get("user") or {}
        if not d.get("login"):
            return ModuleResult()
        url = f"https://crates.io/users/{h}"
        name = d.get("name") or h
        return ModuleResult(findings=[Finding(
            kind="account", source="crates_io_deep",
            title=f"crates.io: {h}",
            url=url,
            snippet=f"Rust package author on crates.io: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "crates_io", "value": h,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def hex_pm_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Elixir hex.pm package author check."""
        h = _h(seed)
        r = await client.get(f"https://hex.pm/api/users/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("username"):
            return ModuleResult()
        url = f"https://hex.pm/users/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="hex_pm_intel",
            title=f"hex.pm: {h}",
            url=url,
            snippet=f"Elixir package author on hex.pm",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hex_pm", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def nuget_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """NuGet (.NET) package author check."""
        h = _h(seed)
        url = f"https://www.nuget.org/profiles/{h}"
        r = await client.get(url, headers=_UA_HTML)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | NuGet Gallery", " - NuGet"]:
            title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
        if not title or title.lower() in ("nuget gallery", "nuget", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="nuget_intel",
            title=f"NuGet: {h}",
            url=url,
            snippet=f".NET package author on NuGet: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "nuget", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def rubygems_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """RubyGems package author check."""
        h = _h(seed)
        url = f"https://rubygems.org/profiles/{h}"
        r = await client.get(url, headers=_UA_HTML)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | RubyGems.org", " - RubyGems"]:
            title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
        if not title or title.lower() in ("rubygems.org", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rubygems_intel",
            title=f"RubyGems: {h}",
            url=url,
            snippet=f"Ruby gem author on RubyGems: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rubygems", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def codewars_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Codewars coding challenge platform."""
        h = _h(seed)
        r = await client.get(f"https://www.codewars.com/api/v1/users/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("username"):
            return ModuleResult()
        url = f"https://www.codewars.com/users/{h}"
        name = d.get("name") or h
        honor = d.get("honor") or 0
        rank = (d.get("ranks") or {}).get("overall", {}).get("name", "")
        return ModuleResult(findings=[Finding(
            kind="account", source="codewars_intel",
            title=f"Codewars: {h}",
            url=url,
            snippet=f"Codewars: {name}, {rank}, {honor} honor points",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "codewars", "value": h,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def exercism_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Exercism coding practice platform."""
        h = _h(seed)
        url = f"https://exercism.org/profiles/{h}"
        r = await client.get(url, headers=_UA_HTML)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Exercism", " on Exercism"]:
            title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
        if not title or title.lower() in ("exercism", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="exercism_intel",
            title=f"Exercism: {h}",
            url=url,
            snippet=f"Exercism coding practice: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "exercism", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def duolingo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Duolingo language learning platform."""
        h = _h(seed)
        r = await client.get(
            f"https://www.duolingo.com/2017-06-30/users?username={h}",
            headers={**_UA, "Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        users = d.get("users") or []
        if not users:
            return ModuleResult()
        user = users[0]
        if str(user.get("username", "")).lower() != h.lower():
            return ModuleResult()
        url = f"https://www.duolingo.com/profile/{h}"
        name = user.get("name") or h
        streak = user.get("streak") or 0
        return ModuleResult(findings=[Finding(
            kind="account", source="duolingo_intel",
            title=f"Duolingo: {h}",
            url=url,
            snippet=f"Duolingo: {name}, {streak} day streak",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "duolingo", "value": h,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def coursera_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Coursera learning platform profile check."""
        h = _h(seed)
        url = f"https://www.coursera.org/user/{h}"
        r = await client.get(url, headers=_UA_HTML)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Coursera", " - Coursera"]:
            title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
        if not title or title.lower() in ("coursera", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="coursera_intel",
            title=f"Coursera: {h}",
            url=url,
            snippet=f"Coursera learner profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "coursera", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def kaggle_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Kaggle data science platform."""
        h = _h(seed)
        url = f"https://www.kaggle.com/{h}"
        r = await client.get(url, headers=_UA_HTML)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Kaggle", " - Kaggle"]:
            title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
        if not title or title.lower() in ("kaggle", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kaggle_intel",
            title=f"Kaggle: {h}",
            url=url,
            snippet=f"Kaggle data science profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kaggle", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def stackoverflow_teams_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Stack Overflow Teams / Career profile."""
        h = _h(seed)
        # Stack Overflow public careers profile
        url = f"https://stackoverflow.com/users/{h}"
        r = await client.get(url, headers=_UA_HTML)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - Stack Overflow", " | Stack Overflow"]:
            title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
        # Also try to extract reputation
        rep_m = re.search(r'"reputation"\s*:\s*(\d+)', r.text)
        rep = int(rep_m.group(1)) if rep_m else 0
        if not title or title.lower() in ("stack overflow", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="stackoverflow_teams_intel",
            title=f"Stack Overflow: {h}",
            url=url,
            snippet=f"Stack Overflow: {title}" + (f", {rep} rep" if rep else ""),
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "stackoverflow", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

