"""Professional networking platform arms — Xing, ResearchGate, Academia.edu,
Slideshare, Speaker Deck, Lanyrd, Sessionize, Speakerdeck.

Passive lookup only — og:title or public JSON API checks.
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


async def xing_profile(client: Client, seed: str) -> ModuleResult:
    """XING (European LinkedIn) profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="xing_profile: no handle")

    url = f"https://www.xing.com/profile/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | XING", " - XING", " – XING"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="xing_profile",
            title=f"XING: {handle}",
            url=url,
            snippet=f"XING professional network profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "xing_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def researchgate_deep(client: Client, seed: str) -> ModuleResult:
    """ResearchGate academic profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="researchgate_deep: no handle")

    url = f"https://www.researchgate.net/profile/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | ResearchGate", " - ResearchGate"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="researchgate_deep",
            title=f"ResearchGate: {handle}",
            url=url,
            snippet=f"ResearchGate academic researcher profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "researchgate_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def academia_edu(client: Client, seed: str) -> ModuleResult:
    """Academia.edu researcher profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="academia_edu: no handle")

    url = f"https://independent.academia.edu/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Academia.edu", " - Academia.edu"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="academia_edu",
            title=f"Academia.edu: {handle}",
            url=url,
            snippet=f"Academia.edu researcher profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "academia_edu",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def speakerdeck_deep(client: Client, seed: str) -> ModuleResult:
    """Speaker Deck presentation profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="speakerdeck_deep: no handle")

    url = f"https://speakerdeck.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" // Speaker Deck", " | Speaker Deck", " - Speaker Deck"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="speakerdeck_deep",
            title=f"Speaker Deck: {handle}",
            url=url,
            snippet=f"Speaker Deck presentation portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "speakerdeck_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def sessionize_deep(client: Client, seed: str) -> ModuleResult:
    """Sessionize conference speaker profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="sessionize_deep: no handle")

    url = f"https://sessionize.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Sessionize", " - Sessionize"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="sessionize_deep",
            title=f"Sessionize: {handle}",
            url=url,
            snippet=f"Sessionize conference speaker profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "sessionize_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def slideshare_deep(client: Client, seed: str) -> ModuleResult:
    """SlideShare presentation profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="slideshare_deep: no handle")

    url = f"https://www.slideshare.net/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | SlideShare", " - SlideShare"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="slideshare_deep",
            title=f"SlideShare: {handle}",
            url=url,
            snippet=f"SlideShare presentation profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "slideshare_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def about_me_deep(client: Client, seed: str) -> ModuleResult:
    """About.me personal page — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="about_me_deep: no handle")

    url = f"https://about.me/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | about.me", " - about.me"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="about_me_deep",
            title=f"About.me: {handle}",
            url=url,
            snippet=f"About.me personal page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "about_me_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def gravatar_profile(client: Client, seed: str) -> ModuleResult:
    """Gravatar public profile — JSON API check for handle."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gravatar_profile: no handle")

    # Gravatar profiles are at gravatar.com/{handle}
    url = f"https://en.gravatar.com/{handle}.json"
    try:
        r = await client.get(url, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        import json
        try:
            data = json.loads(r.text)
        except Exception:
            return ModuleResult()
        entry = (data.get("entry") or [{}])[0]
        display_name = entry.get("displayName") or entry.get("name", {}).get("formatted") or handle
        profile_url = entry.get("profileUrl") or f"https://en.gravatar.com/{handle}"
        return ModuleResult(findings=[Finding(
            kind="account", source="gravatar_profile",
            title=f"Gravatar: {handle}",
            url=profile_url,
            snippet=f"Gravatar public profile: {display_name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gravatar_profile",
                  "value": handle, "url": profile_url, "display_name": display_name},
        )])
    except Exception:
        return ModuleResult()
