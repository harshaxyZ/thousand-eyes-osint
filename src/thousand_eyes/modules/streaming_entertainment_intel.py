"""Streaming and entertainment platform arms.

Covers YouTube deep, Twitch deep, TikTok, Netflix profiles, etc.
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


async def youtube_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """YouTube channel deep lookup with subscriber/video data."""
        h = _h(seed)
        url = f"https://www.youtube.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - YouTube", " – YouTube")
        if not title or title.lower() in ("youtube", ""):
            return ModuleResult()
        # Try to extract subscriber count from page
        sub_m = re.search(r'"subscriberCountText"[^}]+?"simpleText":\s*"([^"]+)"', r.text)
        if not sub_m:
            sub_m = re.search(r'(\d[\d.]+[KMB]?)\s+subscribers?', r.text, re.I)
        snippet = f"YouTube channel: {title}"
        if sub_m:
            snippet += f" — {sub_m.group(1)} subscribers"
        return ModuleResult(findings=[Finding(
            kind="account", source="youtube_deep_intel",
            title=f"YouTube: @{h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "youtube", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def twitch_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Twitch live streaming channel profile."""
        h = _h(seed)
        url = f"https://www.twitch.tv/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Twitch", " | Twitch")
        if not title or title.lower() in ("twitch", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="twitch_deep_intel",
            title=f"Twitch: {h}",
            url=url,
            snippet=f"Twitch streamer: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "twitch", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def tiktok_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TikTok short video creator profile."""
        h = _h(seed)
        url = f"https://www.tiktok.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | TikTok", " (@{h})")
        if not title or title.lower() in ("tiktok", ""):
            return ModuleResult()
        # Try follower count
        follower_m = re.search(r'"followerCount"\s*:\s*(\d+)', r.text)
        snippet = f"TikTok creator: {title}"
        if follower_m:
            followers = int(follower_m.group(1))
            snippet += f" — {followers:,} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="tiktok_deep_intel",
            title=f"TikTok: @{h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tiktok", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def kick_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Kick.com live streaming platform profile."""
        h = _h(seed)
        r = await client.get(
            f"https://kick.com/api/v1/channels/{h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("user"):
            return ModuleResult()
        user = d.get("user") or {}
        name = user.get("username") or h
        followers = d.get("followersCount") or 0
        url = f"https://kick.com/{h}"
        snippet = f"Kick.com streamer: {name}"
        if followers:
            snippet += f" — {followers:,} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="kick_intel",
            title=f"Kick: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kick", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def rumble_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Rumble alternative video platform channel."""
        h = _h(seed)
        url = f"https://rumble.com/c/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Rumble", " | Rumble")
        if not title or title.lower() in ("rumble", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rumble_intel",
            title=f"Rumble: {h}",
            url=url,
            snippet=f"Rumble video channel: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rumble", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def odysee_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Odysee (LBRY) decentralized video channel."""
        h = _h(seed)
        url = f"https://odysee.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Odysee", " | Odysee")
        if not title or title.lower() in ("odysee", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="odysee_intel",
            title=f"Odysee: @{h}",
            url=url,
            snippet=f"Odysee decentralized video: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "odysee", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def dailymotion_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Dailymotion video platform user channel (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.dailymotion.com/user/{h}?fields=username,screenname,followers_total,videos_total",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if d.get("error"):
            return ModuleResult()
        name = d.get("screenname") or d.get("username") or h
        followers = d.get("followers_total", 0)
        videos = d.get("videos_total", 0)
        url = f"https://www.dailymotion.com/{h}"
        snippet = f"Dailymotion: {name}"
        if videos:
            snippet += f" — {videos} videos"
        if followers:
            snippet += f", {followers:,} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="dailymotion_intel",
            title=f"Dailymotion: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "dailymotion", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()

async def vimeo_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Vimeo professional video creator profile."""
        h = _h(seed)
        url = f"https://vimeo.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Vimeo", " | Vimeo")
        if not title or title.lower() in ("vimeo", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vimeo_deep_intel",
            title=f"Vimeo: {h}",
            url=url,
            snippet=f"Vimeo video creator: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vimeo", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

