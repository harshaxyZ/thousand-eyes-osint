"""Sports, esports, and streaming platform intelligence — 15 arms.

Covers live-streaming and gaming-video platforms where handles map 1:1
to on-air streamers, content creators, and esports players.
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
        html,
        re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. twitch_deep_intel  — og:title fallback (no client_id required)
# ---------------------------------------------------------------------------
async def twitch_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.twitch.tv/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Twitch", " | Twitch")
        if not title:
            return ModuleResult()
        # Try to pull follower count from page JSON
        followers = ""
        m = re.search(r'"followers"\s*:\s*(\d+)', r.text)
        if m:
            followers = m.group(1)
        snippet = f"Twitch: {title} (@{h})"
        if followers:
            snippet += f" — {followers} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="twitch_deep_intel",
            title=f"Twitch: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "twitch", "value": h, "url": url,
                  "display_name": title, "followers": followers},
        )])


    # ---------------------------------------------------------------------------
    # 2. youtube_gaming_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def youtube_gaming_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.youtube.com/@{h}/gaming"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - YouTube", " – YouTube")
        if not title:
            return ModuleResult()
        snippet = f"YouTube Gaming: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="youtube_gaming_intel",
            title=f"YouTube Gaming: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "youtube_gaming", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 3. dlive_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def dlive_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://dlive.tv/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - DLive", " | DLive")
        if not title:
            return ModuleResult()
        snippet = f"DLive: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="dlive_intel",
            title=f"DLive: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "dlive", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 4. trovo_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def trovo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://trovo.live/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Trovo", " | Trovo")
        if not title:
            return ModuleResult()
        snippet = f"Trovo: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="trovo_intel",
            title=f"Trovo: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "trovo", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 5. kick_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def kick_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://kick.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Kick", " | Kick")
        if not title:
            return ModuleResult()
        # Try to find follower count
        followers = ""
        m = re.search(r'"followers_count"\s*:\s*(\d+)', r.text)
        if m:
            followers = m.group(1)
        snippet = f"Kick.com: {title} (@{h})"
        if followers:
            snippet += f" — {followers} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="kick_intel",
            title=f"Kick: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kick", "value": h, "url": url,
                  "display_name": title, "followers": followers},
        )])


    # ---------------------------------------------------------------------------
    # 6. rumble_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def rumble_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://rumble.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Rumble", " | Rumble")
        if not title:
            return ModuleResult()
        snippet = f"Rumble: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="rumble_intel",
            title=f"Rumble: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rumble", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 7. odysee_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def odysee_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://odysee.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Odysee", " | Odysee")
        if not title:
            return ModuleResult()
        snippet = f"Odysee/LBRY: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="odysee_intel",
            title=f"Odysee: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "odysee", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 8. bitchute_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def bitchute_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.bitchute.com/channel/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - BitChute", " | BitChute")
        if not title:
            return ModuleResult()
        # Try subscriber count
        subs = ""
        m = re.search(r'(\d[\d,]*)\s+subscriber', r.text, re.I)
        if m:
            subs = m.group(1).replace(",", "")
        snippet = f"BitChute: {title} (@{h})"
        if subs:
            snippet += f" — {subs} subscribers"
        return ModuleResult(findings=[Finding(
            kind="account", source="bitchute_intel",
            title=f"BitChute: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bitchute", "value": h, "url": url,
                  "subscribers": subs},
        )])


    # ---------------------------------------------------------------------------
    # 9. nicovideo_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def nicovideo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.nicovideo.jp/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - ニコニコ動画", " | ニコニコ動画")
        if not title:
            return ModuleResult()
        snippet = f"Niconico: {title} (user/{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="nicovideo_intel",
            title=f"Niconico: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "niconico", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 10. afreecatv_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def afreecatv_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://bj.afreecatv.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - AfreecaTV", " | AfreecaTV")
        if not title:
            return ModuleResult()
        snippet = f"AfreecaTV: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="afreecatv_intel",
            title=f"AfreecaTV: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "afreecatv", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 11. nimo_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def nimo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.nimo.tv/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Nimo TV", " | Nimo TV")
        if not title:
            return ModuleResult()
        snippet = f"Nimo TV: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="nimo_intel",
            title=f"Nimo TV: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "nimo_tv", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 12. booyah_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def booyah_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://booyah.live/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Booyah!", " | Booyah")
        if not title:
            return ModuleResult()
        snippet = f"Booyah: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="booyah_intel",
            title=f"Booyah: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "booyah", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 13. medal_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def medal_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://medal.tv/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Medal", " | Medal")
        if not title:
            return ModuleResult()
        # Try clip count
        clips = ""
        m = re.search(r'(\d[\d,]*)\s+clip', r.text, re.I)
        if m:
            clips = m.group(1).replace(",", "")
        snippet = f"Medal.tv: {title} (@{h})"
        if clips:
            snippet += f" — {clips} clips"
        return ModuleResult(findings=[Finding(
            kind="account", source="medal_intel",
            title=f"Medal.tv: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "medal_tv", "value": h, "url": url,
                  "clips": clips},
        )])


    # ---------------------------------------------------------------------------
    # 14. outplayed_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def outplayed_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://outplayed.gg/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Outplayed", " | Outplayed")
        if not title:
            return ModuleResult()
        snippet = f"Outplayed.gg: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="outplayed_intel",
            title=f"Outplayed.gg: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "outplayed", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 15. streamable_intel
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def streamable_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://streamable.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Streamable", " | Streamable")
        if not title:
            return ModuleResult()
        snippet = f"Streamable: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="streamable_intel",
            title=f"Streamable: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "streamable", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

