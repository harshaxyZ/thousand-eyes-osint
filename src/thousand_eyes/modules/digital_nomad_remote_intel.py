"""Digital nomad, remote work, and freelancing platform arms."""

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


async def nomadlist_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Nomad List digital nomad profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://nomadlist.com/@{h}.json",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        profile = d.get("profile") or {}
        name = profile.get("name") or h
        location = profile.get("location") or {}
        current_city = ""
        current_country = ""
        if isinstance(location, dict):
            current_city = location.get("city") or ""
            current_country = location.get("country") or ""
        trips = d.get("trips") or []
        trip_count = len(trips) if isinstance(trips, list) else 0
        url = f"https://nomadlist.com/@{h}"
        snippet = f"Nomad List: {name}"
        if current_city:
            snippet += f" — {current_city}, {current_country}"
        if trip_count:
            snippet += f" / {trip_count} trips"
        return ModuleResult(findings=[Finding(
            kind="account", source="nomadlist_intel",
            title=f"Nomad List: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "nomadlist", "value": h,
                  "url": url, "display_name": name,
                  "city": current_city, "country": current_country,
                  "trips": trip_count},
        )])
    except Exception:
        return ModuleResult()

async def remote_ok_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """RemoteOK company/talent profile."""
        h = _h(seed)
        url = f"https://remoteok.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Remote OK", " - RemoteOK")
        if not og:
            return ModuleResult()
        snippet = f"RemoteOK: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="remote_ok_intel",
            title=f"RemoteOK: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "remoteok", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def toptal_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Toptal freelancer profile."""
        h = _h(seed)
        url = f"https://www.toptal.com/resume/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Toptal", " - Toptal")
        if not og:
            return ModuleResult()
        snippet = f"Toptal: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="toptal_deep_intel",
            title=f"Toptal: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "toptal", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def malt_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Malt freelancer marketplace (European)."""
        h = _h(seed)
        url = f"https://www.malt.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Malt", " - Malt")
        if not og:
            return ModuleResult()
        snippet = f"Malt: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="malt_intel",
            title=f"Malt: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "malt", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def contra_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Contra independent work platform."""
        h = _h(seed)
        url = f"https://contra.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Contra", " - Contra")
        if not og:
            return ModuleResult()
        snippet = f"Contra: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="contra_intel",
            title=f"Contra: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "contra", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def designs99_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """99designs designer profile."""
        h = _h(seed)
        url = f"https://99designs.com/profiles/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), "'s Design Portfolio", " | 99designs", " - 99designs")
        if not og:
            return ModuleResult()
        snippet = f"99designs: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="99designs_intel",
            title=f"99designs: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "99designs", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def codementor_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Codementor developer mentorship profile."""
        h = _h(seed)
        url = f"https://www.codementor.io/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Codementor", " - Codementor")
        if not og:
            return ModuleResult()
        snippet = f"Codementor: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="codementor_intel",
            title=f"Codementor: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "codementor", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def reedsy_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Reedsy book writing/editing freelancer."""
        h = _h(seed)
        url = f"https://reedsy.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Reedsy", " - Reedsy")
        if not og:
            return ModuleResult()
        snippet = f"Reedsy: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="reedsy_intel",
            title=f"Reedsy: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "reedsy", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def twine_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Twine creative freelancer profile."""
        h = _h(seed)
        url = f"https://www.twine.net/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Twine", " - Twine")
        if not og:
            return ModuleResult()
        snippet = f"Twine: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="twine_intel",
            title=f"Twine: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "twine", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def bark_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bark.com local services professional."""
        h = _h(seed)
        url = f"https://www.bark.com/en/gb/company/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Bark", " - Bark.com")
        if not og:
            return ModuleResult()
        snippet = f"Bark: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="bark_intel",
            title=f"Bark: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bark", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def taskrabbit_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TaskRabbit tasker profile."""
        h = _h(seed)
        url = f"https://www.taskrabbit.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | TaskRabbit", " - TaskRabbit")
        if not og:
            return ModuleResult()
        snippet = f"TaskRabbit: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="taskrabbit_intel",
            title=f"TaskRabbit: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "taskrabbit", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def gigsalad_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GigSalad event entertainment profile."""
        h = _h(seed)
        url = f"https://www.gigsalad.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | GigSalad", " - GigSalad")
        if not og:
            return ModuleResult()
        snippet = f"GigSalad: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="gigsalad_intel",
            title=f"GigSalad: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "gigsalad", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def alignable_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Alignable small business network profile."""
        h = _h(seed)
        url = f"https://www.alignable.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Alignable", " - Alignable")
        if not og:
            return ModuleResult()
        snippet = f"Alignable: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="alignable_intel",
            title=f"Alignable: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "alignable", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def proofhub_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ProofHub project management profile."""
        h = _h(seed)
        url = f"https://www.proofhub.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | ProofHub", " - ProofHub")
        if not og:
            return ModuleResult()
        snippet = f"ProofHub: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="proofhub_intel",
            title=f"ProofHub: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "proofhub", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def superpeer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Superpeer creator coaching profile."""
        h = _h(seed)
        url = f"https://superpeer.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Superpeer", " - Superpeer")
        if not og:
            return ModuleResult()
        snippet = f"Superpeer: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="superpeer_intel",
            title=f"Superpeer: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "superpeer", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

