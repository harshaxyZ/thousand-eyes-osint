"""New social platform arms — ProductHunt, IndieHackers, Wellfound/AngelList, Mastodon.social,
Bluesky, Threads, BeReal, VSCO, Tumblr deep, DeviantArt deep, ArtStation deep.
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


async def producthunt(client: Client, seed: str) -> ModuleResult:
    """Product Hunt maker profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="producthunt: no handle")

    url = f"https://www.producthunt.com/@{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Product Hunt", " | Product Hunt"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="producthunt",
            title=f"Product Hunt: {handle}",
            url=url,
            snippet=f"Product Hunt maker profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "producthunt",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def indiehackers(client: Client, seed: str) -> ModuleResult:
    """Indie Hackers founder profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="indiehackers: no handle")

    url = f"https://www.indiehackers.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Indie Hackers", " | Indie Hackers"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="indiehackers",
            title=f"Indie Hackers: {handle}",
            url=url,
            snippet=f"Indie Hackers founder profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "indiehackers",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def angel_co(client: Client, seed: str) -> ModuleResult:
    """AngelList/Wellfound profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="angel_co: no handle")

    url = f"https://angel.co/u/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | AngelList", " - AngelList", " | Wellfound", " - Wellfound"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="angel_co",
            title=f"AngelList: {handle}",
            url=url,
            snippet=f"AngelList startup profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "angel_co",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def wellfound(client: Client, seed: str) -> ModuleResult:
    """Wellfound (formerly AngelList Talent) profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="wellfound: no handle")

    url = f"https://wellfound.com/u/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Wellfound", " - Wellfound"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="wellfound",
            title=f"Wellfound: {handle}",
            url=url,
            snippet=f"Wellfound talent profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wellfound",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def mastodon_social(client: Client, seed: str) -> ModuleResult:
    """Mastodon.social profile — JSON API check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="mastodon_social: no handle")

    api_url = f"https://mastodon.social/api/v1/accounts/lookup?acct={handle}"
    try:
        r = await client.get(api_url, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        import json
        try:
            data = json.loads(r.text)
        except Exception:
            return ModuleResult()
        acct = data.get("acct") or handle
        display_name = data.get("display_name") or acct
        profile_url = data.get("url") or f"https://mastodon.social/@{handle}"
        return ModuleResult(findings=[Finding(
            kind="account", source="mastodon_social",
            title=f"Mastodon.social: @{handle}",
            url=profile_url,
            snippet=f"Mastodon.social fediverse profile: {display_name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mastodon_social",
                  "value": handle, "url": profile_url, "display_name": display_name},
        )])
    except Exception:
        return ModuleResult()


async def bluesky_deep(client: Client, seed: str) -> ModuleResult:
    """Bluesky profile via bsky.app — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="bluesky_deep: no handle")

    # Accept both plain handle and handle.bsky.social
    bsky_handle = handle if "." in handle else f"{handle}.bsky.social"
    url = f"https://bsky.app/profile/{bsky_handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" on Bluesky", " — Bluesky", " | Bluesky"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bluesky_deep",
            title=f"Bluesky: {handle}",
            url=url,
            snippet=f"Bluesky social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bluesky_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def threads_deep(client: Client, seed: str) -> ModuleResult:
    """Threads (Meta) profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="threads_deep: no handle")

    url = f"https://www.threads.net/@{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" on Threads", " (@{})".format(handle), " | Threads"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="threads_deep",
            title=f"Threads: @{handle}",
            url=url,
            snippet=f"Threads social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "threads_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def bereal_profile(client: Client, seed: str) -> ModuleResult:
    """BeReal profile — 200 vs 404 check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="bereal_profile: no handle")

    url = f"https://bere.al/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            title = handle
        for suffix in [" - BeReal", " | BeReal"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        return ModuleResult(findings=[Finding(
            kind="account", source="bereal_profile",
            title=f"BeReal: {handle}",
            url=url,
            snippet=f"BeReal photo-sharing profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bereal_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def vsco(client: Client, seed: str) -> ModuleResult:
    """VSCO photography profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="vsco: no handle")

    url = f"https://vsco.co/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | VSCO", " - VSCO"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vsco",
            title=f"VSCO: {handle}",
            url=url,
            snippet=f"VSCO photography profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vsco",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def tumblr_deep(client: Client, seed: str) -> ModuleResult:
    """Tumblr blog profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tumblr_deep: no handle")

    url = f"https://{handle}.tumblr.com"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            m = re.search(r"<title[^>]*>([^<]+)</title>", r.text, re.I)
            title = m.group(1).strip() if m else handle
        if not title or "tumblr" == title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tumblr_deep",
            title=f"Tumblr: {handle}",
            url=url,
            snippet=f"Tumblr blog: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tumblr_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def deviantart_deep(client: Client, seed: str) -> ModuleResult:
    """DeviantArt artist profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="deviantart_deep: no handle")

    url = f"https://www.deviantart.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" on DeviantArt", " | DeviantArt"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="deviantart_deep",
            title=f"DeviantArt: {handle}",
            url=url,
            snippet=f"DeviantArt artist profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "deviantart_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def artstation_deep(client: Client, seed: str) -> ModuleResult:
    """ArtStation artist portfolio — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="artstation_deep: no handle")

    url = f"https://www.artstation.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - ArtStation", " | ArtStation"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="artstation_deep",
            title=f"ArtStation: {handle}",
            url=url,
            snippet=f"ArtStation artist portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "artstation_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
