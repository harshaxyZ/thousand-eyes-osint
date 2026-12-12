"""Podcast, video, and audio media platform intelligence arms.

Covers podcast hosting platforms, podcast directories, and alternative video
platforms — all keyless og:title or JSON scrapes.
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
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def anchor_fm_intel(client: Client, seed: str) -> ModuleResult:
    """Anchor.fm / Spotify podcast host profile."""
    h = _h(seed)
    url = f"https://anchor.fm/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), f" by {h} | Anchor", " | Anchor")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="anchor_fm_intel",
            title=f"Anchor/Spotify Podcast: {og}",
            url=url, snippet=f"Anchor.fm podcast host: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "anchor_fm", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def buzzsprout_intel(client: Client, seed: str) -> ModuleResult:
    """Buzzsprout podcast hosting profile."""
    h = _h(seed)
    url = f"https://www.buzzsprout.com/people/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="buzzsprout_intel",
            title=f"Buzzsprout: {og}",
            url=url, snippet=f"Buzzsprout podcast host: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "buzzsprout", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def spreaker_intel(client: Client, seed: str) -> ModuleResult:
    """Spreaker radio/podcast platform profile."""
    h = _h(seed)
    url = f"https://www.spreaker.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Spreaker")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="spreaker_intel",
            title=f"Spreaker: {og}",
            url=url, snippet=f"Spreaker radio/podcast: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "spreaker", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def transistorfm_intel(client: Client, seed: str) -> ModuleResult:
    """Transistor.fm podcast show page."""
    h = _h(seed)
    url = f"https://transistor.fm/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="transistorfm_intel",
            title=f"Transistor.fm: {og}",
            url=url, snippet=f"Transistor.fm podcast: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "transistorfm", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def castos_intel(client: Client, seed: str) -> ModuleResult:
    """Castos podcast platform profile."""
    h = _h(seed)
    url = f"https://app.castos.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="castos_intel",
            title=f"Castos: {og}",
            url=url, snippet=f"Castos podcast: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "castos", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def captivate_intel(client: Client, seed: str) -> ModuleResult:
    """Captivate.fm podcast platform show page."""
    h = _h(seed)
    url = f"https://{h}.captivate.fm"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="captivate_intel",
            title=f"Captivate.fm: {og}",
            url=url, snippet=f"Captivate.fm podcast: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "captivate_fm", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def libsyn_intel(client: Client, seed: str) -> ModuleResult:
    """Libsyn podcast hosting subdomain."""
    h = _h(seed)
    url = f"https://{h}.libsyn.com"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="libsyn_intel",
            title=f"Libsyn: {og}",
            url=url, snippet=f"Libsyn podcast host: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "libsyn", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def podchaser_intel(client: Client, seed: str) -> ModuleResult:
    """Podchaser podcast database creator profile."""
    h = _h(seed)
    url = f"https://www.podchaser.com/creators/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on Podchaser")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="podchaser_intel",
            title=f"Podchaser: {og}",
            url=url, snippet=f"Podchaser podcast creator: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "podchaser", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def listen_notes_intel(client: Client, seed: str) -> ModuleResult:
    """Listen Notes podcast search and directory."""
    h = _h(seed)
    url = f"https://www.listennotes.com/podcasts/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="listen_notes_intel",
            title=f"Listen Notes: {og}",
            url=url, snippet=f"Listen Notes podcast: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "listen_notes", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def podcast_index_intel(client: Client, seed: str) -> ModuleResult:
    """Podcast Index directory JSON search by term."""
    h = _h(seed)
    url = f"https://api.podcastindex.org/api/1.0/search/byterm?q={h}&max=1"
    try:
        r = await client.get(url, headers={**_UA, "Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        data = r.json()
        feeds = data.get("feeds") or []
        if not feeds:
            return ModuleResult()
        feed = feeds[0]
        title = feed.get("title", "")
        feed_url = feed.get("link") or feed.get("url") or url
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="podcast_index_intel",
            title=f"Podcast Index: {title}",
            url=feed_url, snippet=f"Podcast Index directory: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "podcast_index", "value": h,
                  "url": feed_url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def vimeo_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Vimeo video creator profile."""
    h = _h(seed)
    url = f"https://vimeo.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " on Vimeo")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vimeo_deep_intel",
            title=f"Vimeo: {og}",
            url=url, snippet=f"Vimeo video creator: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "vimeo", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def dailymotion_intel(client: Client, seed: str) -> ModuleResult:
    """Dailymotion video channel profile."""
    h = _h(seed)
    url = f"https://www.dailymotion.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Dailymotion")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dailymotion_intel",
            title=f"Dailymotion: {og}",
            url=url, snippet=f"Dailymotion channel: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "dailymotion", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def rumble_intel(client: Client, seed: str) -> ModuleResult:
    """Rumble video platform channel profile."""
    h = _h(seed)
    url = f"https://rumble.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Rumble")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rumble_intel",
            title=f"Rumble: {og}",
            url=url, snippet=f"Rumble video channel: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "rumble", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def odysee_intel(client: Client, seed: str) -> ModuleResult:
    """Odysee/LBRY decentralized video channel profile."""
    h = _h(seed)
    url = f"https://odysee.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="odysee_intel",
            title=f"Odysee: {og}",
            url=url, snippet=f"Odysee/LBRY decentralized video: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "odysee", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def bitchute_intel(client: Client, seed: str) -> ModuleResult:
    """BitChute video platform channel profile."""
    h = _h(seed)
    url = f"https://www.bitchute.com/channel/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | BitChute")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bitchute_intel",
            title=f"BitChute: {og}",
            url=url, snippet=f"BitChute video channel: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bitchute", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()
