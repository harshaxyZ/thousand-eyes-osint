"""Miscellaneous link aggregator and micro-site platform arm — About.me, Linktree deep,
Taplink, Carrd, Notion public, Bio.link, Beacons.ai, Milkshake.

Link-in-bio platforms are OSINT goldmines: they aggregate ALL platform links
in one place and often include the creator's real name and photo.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.I)
    return m.group(1).strip() if m else ""


async def about_me_profile(client: Client, seed: str) -> ModuleResult:
    """About.me: personal landing page — og:title exposes real name and bio."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="about_me_profile: no handle")

    url = f"https://about.me/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | about.me", " - about.me", " | About.me"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("about.me", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="about_me_profile",
            title=f"About.me: {handle}",
            url=url,
            snippet=f"About.me personal page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "about_me_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def linktree_deep(client: Client, seed: str) -> ModuleResult:
    """Linktree: link-in-bio aggregator — og:title exposes real name and all linked accounts."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="linktree_deep: no handle")

    url = f"https://linktr.ee/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        # Format: "Name | Linktree" or "handle | Linktree"
        for suf in [" | Linktree", " - Linktree"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("linktree", ""):
            return ModuleResult()

        # Extract any embedded link URLs from the page (Linktree goldmine)
        link_matches = re.findall(
            r'"url"\s*:\s*"(https?://[^"]{5,100})"', r.text
        )
        findings = [Finding(
            kind="account", source="linktree_deep",
            title=f"Linktree: {handle}",
            url=url,
            snippet=f"Linktree bio page: {title} ({len(link_matches)} links)",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "linktree_deep",
                  "value": handle, "url": url, "display_name": title,
                  "link_count": len(link_matches)},
        )]
        return ModuleResult(findings=findings)
    except Exception:
        return ModuleResult()


async def taplink(client: Client, seed: str) -> ModuleResult:
    """Taplink: mobile link-in-bio page — og:title exposes creator name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="taplink: no handle")

    url = f"https://taplink.cc/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Taplink", " - Taplink"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("taplink", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="taplink",
            title=f"Taplink: {handle}",
            url=url,
            snippet=f"Taplink link-in-bio page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "taplink",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def carrd_site(client: Client, seed: str) -> ModuleResult:
    """Carrd: simple personal site builder — og:title exposes site owner name."""
    handle = seed.strip().lstrip("@").lower()
    if not handle:
        return ModuleResult(skipped="carrd_site: no handle")

    url = f"https://{handle}.carrd.co"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        # Strip carrd branding if present
        for suf in [" | Carrd", " - Carrd"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title:
            title = handle
        return ModuleResult(findings=[Finding(
            kind="account", source="carrd_site",
            title=f"Carrd: {handle}",
            url=url,
            snippet=f"Carrd personal site: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "carrd_site",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def notion_public(client: Client, seed: str) -> ModuleResult:
    """Notion: note-taking tool — public user/workspace page check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="notion_public: no handle")

    url = f"https://www.notion.so/@{handle}"
    try:
        r = await client.get(url)
        if r.status_code == 200:
            title = _og(r.text)
            for suf in [" | Notion", " - Notion", "'s Notion"]:
                if suf.lower() in title.lower():
                    title = title[:title.lower().rfind(suf.lower())].strip()
            if title and title.lower() not in ("notion", ""):
                return ModuleResult(findings=[Finding(
                    kind="account", source="notion_public",
                    title=f"Notion: {handle}",
                    url=url,
                    snippet=f"Notion public profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "notion_public",
                          "value": handle, "url": url, "display_name": title},
                )])
        return ModuleResult()
    except Exception:
        return ModuleResult()


async def bio_link(client: Client, seed: str) -> ModuleResult:
    """Bio.link: simple link-in-bio page — og:title exposes creator name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="bio_link: no handle")

    url = f"https://bio.link/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Bio.link", " - Bio.link", " | bio.link"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("bio.link", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bio_link",
            title=f"Bio.link: {handle}",
            url=url,
            snippet=f"Bio.link creator page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bio_link",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def beacons_ai(client: Client, seed: str) -> ModuleResult:
    """Beacons.ai: creator link-in-bio — JSON API exposes all linked accounts."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="beacons_ai: no handle")

    url = f"https://beacons.ai/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Beacons", " - Beacons", " | beacons.ai"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("beacons", "beacons.ai", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="beacons_ai",
            title=f"Beacons.ai: {handle}",
            url=url,
            snippet=f"Beacons.ai creator page: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "beacons_ai",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def milkshake_app(client: Client, seed: str) -> ModuleResult:
    """Milkshake: mobile website builder for creators — og:title exposes creator name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="milkshake_app: no handle")

    url = f"https://milksh.ak/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Milkshake", " - Milkshake"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("milkshake", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="milkshake_app",
            title=f"Milkshake: {handle}",
            url=url,
            snippet=f"Milkshake creator site: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "milkshake_app",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
