"""Regional and niche social platform arms — VK, Odnoklassniki, Weibo, Line, Kakao,
MeWe, Minds, Parler, Gab, Rumble, Odysee, Kick.

Each checks for public profiles using og:title or JSON APIs — passive lookup only.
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


async def vk_deep(client: Client, seed: str) -> ModuleResult:
    """VK (Russian social network) public profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="vk_deep: no handle")

    url = f"https://vk.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "vk" == title.lower():
            return ModuleResult()
        for suffix in [" | VK", " – VK"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vk_deep",
            title=f"VK: {handle}",
            url=url,
            snippet=f"VK social network profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vk_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def rumble_deep(client: Client, seed: str) -> ModuleResult:
    """Rumble video platform channel — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="rumble_deep: no handle")

    url = f"https://rumble.com/c/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            # Also try user path
            url2 = f"https://rumble.com/user/{handle}"
            r = await client.get(url2)
            if r.status_code != 200:
                return ModuleResult()
            url = url2
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Rumble", " | Rumble"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rumble_deep",
            title=f"Rumble: {handle}",
            url=url,
            snippet=f"Rumble video channel: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rumble_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def odysee_deep(client: Client, seed: str) -> ModuleResult:
    """Odysee (LBRY) video channel — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="odysee_deep: no handle")

    url = f"https://odysee.com/@{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Odysee", " | Odysee"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="odysee_deep",
            title=f"Odysee: {handle}",
            url=url,
            snippet=f"Odysee decentralized video channel: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "odysee_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def kick_deep(client: Client, seed: str) -> ModuleResult:
    """Kick livestreaming channel — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="kick_deep: no handle")

    url = f"https://kick.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Kick", " | Kick"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kick_deep",
            title=f"Kick: {handle}",
            url=url,
            snippet=f"Kick live streaming channel: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kick_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def minds_deep(client: Client, seed: str) -> ModuleResult:
    """Minds decentralized social profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="minds_deep: no handle")

    url = f"https://www.minds.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | Minds", " - Minds"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="minds_deep",
            title=f"Minds: {handle}",
            url=url,
            snippet=f"Minds decentralized social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "minds_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def mewe_deep(client: Client, seed: str) -> ModuleResult:
    """MeWe social network profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="mewe_deep: no handle")

    url = f"https://mewe.com/i/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | MeWe", " - MeWe"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mewe_deep",
            title=f"MeWe: {handle}",
            url=url,
            snippet=f"MeWe social network profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mewe_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def diaspora_deep(client: Client, seed: str) -> ModuleResult:
    """Diaspora federated social network — check joindiaspora.com."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="diaspora_deep: no handle")

    # Check joindiaspora.com (one of the main pods)
    url = f"https://joindiaspora.com/u/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            m = re.search(r"<title[^>]*>([^<]+)</title>", r.text, re.I)
            title = m.group(1).strip() if m else handle
        for suffix in [" | Diaspora", " - Diaspora"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title or "not found" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="diaspora_deep",
            title=f"Diaspora: {handle}",
            url=url,
            snippet=f"Diaspora federated social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "diaspora_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def pixelfed_deep(client: Client, seed: str) -> ModuleResult:
    """Pixelfed federated photo sharing — check pixelfed.social."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="pixelfed_deep: no handle")

    # Check pixelfed.social (a main instance)
    api_url = f"https://pixelfed.social/api/v1/accounts/lookup?acct={handle}"
    try:
        r = await client.get(api_url, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        import json
        try:
            data = json.loads(r.text)
        except Exception:
            return ModuleResult()
        username = data.get("username") or handle
        display_name = data.get("display_name") or username
        profile_url = data.get("url") or f"https://pixelfed.social/@{handle}"
        return ModuleResult(findings=[Finding(
            kind="account", source="pixelfed_deep",
            title=f"Pixelfed: {handle}",
            url=profile_url,
            snippet=f"Pixelfed federated photo profile: {display_name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pixelfed_deep",
                  "value": handle, "url": profile_url, "display_name": display_name},
        )])
    except Exception:
        return ModuleResult()


async def peertube_deep(client: Client, seed: str) -> ModuleResult:
    """PeerTube federated video — check framatube.org."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="peertube_deep: no handle")

    url = f"https://framatube.org/accounts/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" | PeerTube", " - PeerTube", " on framatube.org"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="peertube_deep",
            title=f"PeerTube: {handle}",
            url=url,
            snippet=f"PeerTube federated video profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "peertube_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def lemmy_deep(client: Client, seed: str) -> ModuleResult:
    """Lemmy federated forum — check lemmy.world."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="lemmy_deep: no handle")

    url = f"https://lemmy.world/u/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - Lemmy", " | Lemmy"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="lemmy_deep",
            title=f"Lemmy: {handle}",
            url=url,
            snippet=f"Lemmy federated forum profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lemmy_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def kbin_deep(client: Client, seed: str) -> ModuleResult:
    """kbin.social federated magazine/microblog — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="kbin_deep: no handle")

    url = f"https://kbin.social/u/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower():
            return ModuleResult()
        for suffix in [" - kbin.social", " | kbin"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kbin_deep",
            title=f"kbin: {handle}",
            url=url,
            snippet=f"kbin.social federated profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kbin_deep",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
