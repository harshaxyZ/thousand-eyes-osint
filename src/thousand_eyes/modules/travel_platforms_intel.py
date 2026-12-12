"""Travel and hospitality platform arms.

All passive — public profile pages, no login required.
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


async def tripadvisor_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TripAdvisor member profile lookup."""
        h = _h(seed)
        url = f"https://www.tripadvisor.com/members/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - TripAdvisor", " | TripAdvisor")
        if not title or title.lower() in ("tripadvisor", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tripadvisor_intel",
            title=f"TripAdvisor: {h}",
            url=url,
            snippet=f"TripAdvisor travel member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tripadvisor", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def couchsurfing_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Couchsurfing traveler profile lookup."""
        h = _h(seed)
        url = f"https://www.couchsurfing.com/people/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Couchsurfing", " - Couchsurfing")
        if not title or title.lower() in ("couchsurfing", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="couchsurfing_intel",
            title=f"Couchsurfing: {h}",
            url=url,
            snippet=f"Couchsurfing travel profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "couchsurfing", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def nomadlist_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """NomadList digital nomad profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://nomadlist.com/@{h}.json",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("name") or h
        if not name:
            return ModuleResult()
        url = f"https://nomadlist.com/@{h}"
        trips = d.get("trips", [])
        cities = len(trips)
        snippet = f"NomadList: {name}"
        if cities:
            snippet += f" — {cities} cities visited"
        return ModuleResult(findings=[Finding(
            kind="account", source="nomadlist_intel",
            title=f"NomadList: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "nomadlist", "value": h,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def polarsteps_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Polarsteps travel tracking profile."""
        h = _h(seed)
        url = f"https://www.polarsteps.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Polarsteps", " - Polarsteps")
        if not title or title.lower() in ("polarsteps", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="polarsteps_intel",
            title=f"Polarsteps: {h}",
            url=url,
            snippet=f"Polarsteps travel journal: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "polarsteps", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def inatgo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """iNaturalist biodiversity observation profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.inaturalist.org/v1/users/{h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        results = d.get("results", [])
        if not results:
            return ModuleResult()
        user = results[0]
        name = user.get("name") or user.get("login") or h
        login = user.get("login") or h
        observations = user.get("observations_count", 0)
        url = f"https://www.inaturalist.org/people/{login}"
        snippet = f"iNaturalist: {name}"
        if observations:
            snippet += f" — {observations} observations"
        return ModuleResult(findings=[Finding(
            kind="account", source="inatgo_intel",
            title=f"iNaturalist: {login}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "inaturalist", "value": login,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def travelblog_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TravelBlog.org travel blogger profile."""
        h = _h(seed)
        url = f"https://www.travelblog.org/Bloggers/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "'s Travel Blog", " Travel Blog | TravelBlog.org")
        if not title or title.lower() in ("travelblog", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="travelblog_intel",
            title=f"TravelBlog: {h}",
            url=url,
            snippet=f"TravelBlog blogger: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "travelblog", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

