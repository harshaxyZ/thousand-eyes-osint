"""Tech community platform arms — dev forums, Q&A, hacking communities.

All passive — public profile pages and APIs only.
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


async def lobsters_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Lobste.rs tech link aggregator profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://lobste.rs/u/{h}.json",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if str(d.get("username", "")).lower() != h.lower():
            return ModuleResult()
        url = d.get("url") or f"https://lobste.rs/u/{h}"
        name = d.get("username") or h
        karma = d.get("karma", 0)
        snippet = f"Lobste.rs tech community: {name}"
        if karma:
            snippet += f" (karma: {karma})"
        return ModuleResult(findings=[Finding(
            kind="account", source="lobsters_intel",
            title=f"Lobste.rs: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lobsters", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def tildes_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Tildes.net cooperative tech community profile."""
        h = _h(seed)
        url = f"https://tildes.net/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Tildes", " | Tildes")
        if not title or title.lower() in ("tildes", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tildes_intel",
            title=f"Tildes: {h}",
            url=url,
            snippet=f"Tildes.net community member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tildes", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def fosstodon_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Fosstodon FOSS/tech Mastodon instance lookup (ActivityPub API)."""
        h = _h(seed)
        r = await client.get(
            f"https://fosstodon.org/api/v1/accounts/lookup?acct={h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("display_name") or d.get("username") or h
        username = d.get("username") or h
        url = d.get("url") or f"https://fosstodon.org/@{h}"
        followers = d.get("followers_count", 0)
        snippet = f"Fosstodon FOSS community: {name}"
        if followers:
            snippet += f" ({followers} followers)"
        return ModuleResult(findings=[Finding(
            kind="account", source="fosstodon_intel",
            title=f"Fosstodon: @{username}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "fosstodon", "value": username,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def codenewbie_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """CodeNewbie community profile."""
        h = _h(seed)
        url = f"https://community.codenewbie.org/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - CodeNewbie Community", " | CodeNewbie")
        if not title or title.lower() in ("codenewbie", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="codenewbie_intel",
            title=f"CodeNewbie: {h}",
            url=url,
            snippet=f"CodeNewbie community member: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "codenewbie", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def showwcase_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Showwcase developer portfolio profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://cache.showwcase.com/users/{h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("username"):
            return ModuleResult()
        name = d.get("displayName") or d.get("username") or h
        url = f"https://www.showwcase.com/{h}"
        bio = (d.get("headline") or d.get("bio") or "")[:100]
        snippet = f"Showwcase developer: {name}"
        if bio:
            snippet += f" — {bio}"
        return ModuleResult(findings=[Finding(
            kind="account", source="showwcase_intel",
            title=f"Showwcase: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "showwcase", "value": h,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def daily_dev_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """daily.dev developer community profile."""
        h = _h(seed)
        url = f"https://app.daily.dev/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | daily.dev", " - daily.dev")
        if not title or title.lower() in ("daily.dev", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="daily_dev_intel",
            title=f"daily.dev: {h}",
            url=url,
            snippet=f"daily.dev developer community: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "daily_dev", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def hashnode_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Hashnode developer blog profile."""
        h = _h(seed)
        url = f"https://hashnode.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Hashnode", " | Hashnode")
        if not title or title.lower() in ("hashnode", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="hashnode_deep_intel",
            title=f"Hashnode: @{h}",
            url=url,
            snippet=f"Hashnode developer blog: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hashnode", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def codenewbie_podcast_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SpeakerDeck presentation slides profile."""
        h = _h(seed)
        url = f"https://speakerdeck.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Speaker Deck", " | Speaker Deck")
        if not title or title.lower() in ("speaker deck", "speakerdeck", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="codenewbie_podcast_intel",
            title=f"SpeakerDeck: {h}",
            url=url,
            snippet=f"Speaker Deck presentation profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "speakerdeck", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def sourceforge_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SourceForge open source project hub profile."""
        h = _h(seed)
        url = f"https://sourceforge.net/u/{h}/profile/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - SourceForge", " | SourceForge")
        if not title or title.lower() in ("sourceforge", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="sourceforge_intel",
            title=f"SourceForge: {h}",
            url=url,
            snippet=f"SourceForge open source developer: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "sourceforge", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

