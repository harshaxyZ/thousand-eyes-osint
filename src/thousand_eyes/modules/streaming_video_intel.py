"""Streaming video platform intelligence — 15 arms.

Covers YouTube (oEmbed JSON), Dailymotion (JSON API), Twitch, Vimeo,
PeerTube, LBRY/Odysee, Wistia, Uscreen, JW Player and more.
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
# 1. youtube_channel_deep_intel  — oEmbed JSON API
# ---------------------------------------------------------------------------
async def youtube_channel_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        # Try @handle first
        r = await client.get(
            f"https://www.youtube.com/oembed?url=https://www.youtube.com/@{h}&format=json",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            # Fallback: /c/ URL
            r = await client.get(
                f"https://www.youtube.com/oembed?url=https://www.youtube.com/c/{h}&format=json",
                headers={"Accept": "application/json"},
            )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        author_name = d.get("author_name") or h
        url = d.get("author_url") or f"https://www.youtube.com/@{h}"
        snippet = f"YouTube: {author_name} ({url})"
        return ModuleResult(findings=[Finding(
            kind="account", source="youtube_channel_deep_intel",
            title=f"YouTube: {author_name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "youtube", "value": h,
                  "url": url, "display_name": author_name},
        )])


    # ---------------------------------------------------------------------------
    # 2. twitch_streamer_intel  — og:title + follower count regex
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def twitch_streamer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.twitch.tv/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " - Twitch", " | Twitch")
        if not title or title.lower() in ("twitch", ""):
            return ModuleResult()
        # Try to extract follower count from meta description
        followers = ""
        desc_m = re.search(r'<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']+)["\']', r.text, re.I)
        if desc_m:
            fc_m = re.search(r'([\d,]+)\s+follow', desc_m.group(1), re.I)
            if fc_m:
                followers = fc_m.group(1)
        snippet = f"Twitch: {title} (@{h})"
        if followers:
            snippet += f" — {followers} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="twitch_streamer_intel",
            title=f"Twitch: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "twitch", "value": h, "url": url,
                  "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 3. dailymotion_intel  — Dailymotion public JSON API
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def dailymotion_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://api.dailymotion.com/user/{h}?fields=username,screenname,description,followers_total,videos_total",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if d.get("error"):
            return ModuleResult()
        username = d.get("username") or h
        screenname = d.get("screenname") or ""
        description = d.get("description") or ""
        followers = d.get("followers_total") or 0
        videos = d.get("videos_total") or 0
        url = f"https://www.dailymotion.com/{username}"
        snippet = f"Dailymotion: {screenname or username}"
        if videos:
            snippet += f" — {videos} videos"
        if followers:
            snippet += f", {followers} followers"
        if description:
            snippet += f" / {description[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="dailymotion_intel",
            title=f"Dailymotion: {screenname or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "dailymotion", "value": h,
                  "url": url, "display_name": username,
                  "followers": followers, "videos": videos},
        )])


    # ---------------------------------------------------------------------------
    # 4. vimeo_deep_intel  — og:title + follower count
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def vimeo_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://vimeo.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " on Vimeo", " | Vimeo")
        if not title:
            return ModuleResult()
        snippet = f"Vimeo: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="vimeo_deep_intel",
            title=f"Vimeo: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "vimeo", "value": h, "url": url,
                  "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 5. peertube_intel  — PeerTube social.coop JSON API
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def peertube_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://peertube.social/api/v1/accounts/{h}",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("displayName") or d.get("name") or h
        description = d.get("description") or ""
        followers = d.get("followersCount") or 0
        url = d.get("url") or f"https://peertube.social/accounts/{h}"
        snippet = f"PeerTube: {name}"
        if followers:
            snippet += f" — {followers} followers"
        if description:
            snippet += f" / {description[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="peertube_intel",
            title=f"PeerTube: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "peertube", "value": h, "url": url,
                  "display_name": name, "followers": followers},
        )])


    # ---------------------------------------------------------------------------
    # 6. lbry_intel  — LBRY / Odysee og:title
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def lbry_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://odysee.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " — Odysee", " - Odysee")
        if not title:
            return ModuleResult()
        snippet = f"Odysee/LBRY: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="lbry_intel",
            title=f"Odysee: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "odysee", "value": h, "url": url,
                  "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 7. brightcove_intel  — Brightcove video platform search
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def brightcove_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://players.brightcove.net/{h}/index.html"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Brightcove", " - Brightcove")
        if not title:
            return ModuleResult()
        snippet = f"Brightcove player: {h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="brightcove_intel",
            title=f"Brightcove: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "brightcove", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 8. wistia_intel  — Wistia channel og:title
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def wistia_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.wistia.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Wistia", " - Wistia")
        if not title:
            return ModuleResult()
        snippet = f"Wistia: {title} ({h}.wistia.com)"
        return ModuleResult(findings=[Finding(
            kind="account", source="wistia_intel",
            title=f"Wistia: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "wistia", "value": h, "url": url,
                  "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 9. uscreen_intel  — Uscreen streaming platform
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def uscreen_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.uscreen.tv"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Uscreen", " - Uscreen")
        if not title:
            return ModuleResult()
        snippet = f"Uscreen: {title} ({h}.uscreen.tv)"
        return ModuleResult(findings=[Finding(
            kind="account", source="uscreen_intel",
            title=f"Uscreen: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "uscreen", "value": h, "url": url,
                  "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 10. vzaar_intel  — Vzaar video platform
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def vzaar_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://app.vzaar.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | vzaar", " - vzaar")
        if not title:
            return ModuleResult()
        snippet = f"Vzaar: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="vzaar_intel",
            title=f"Vzaar: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "vzaar", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 11. jwplayer_intel  — JW Player content feed JSON
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def jwplayer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://content.jwplatform.com/feeds/{h}.json",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        title = d.get("title") or d.get("playlist", [{}])[0].get("title") if d.get("playlist") else ""
        if not title:
            return ModuleResult()
        url = f"https://content.jwplatform.com/feeds/{h}.json"
        snippet = f"JW Player feed: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="jwplayer_intel",
            title=f"JW Player: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "jwplayer", "value": h, "url": url,
                  "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 12. kaltura_intel  — Kaltura CDN check
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def kaltura_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://cdnapisec.kaltura.com/p/{h}/sp/{h}00/playManifest"
        r = await client.get(url, headers=_UA)
        if r.status_code not in (200, 302, 403):
            return ModuleResult()
        snippet = f"Kaltura CDN partner: {h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="kaltura_intel",
            title=f"Kaltura: Partner {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "kaltura", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 13. sproutvideo_intel  — SproutVideo profile
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def sproutvideo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://sproutvideo.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | SproutVideo", " - SproutVideo")
        if not title:
            return ModuleResult()
        snippet = f"SproutVideo: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="sproutvideo_intel",
            title=f"SproutVideo: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "sproutvideo", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 14. vidyard_intel  — Vidyard share page
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def vidyard_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://share.vidyard.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Vidyard", " - Vidyard")
        if not title:
            return ModuleResult()
        snippet = f"Vidyard: {title} ({h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="vidyard_intel",
            title=f"Vidyard: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "vidyard", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 15. vzaar_deep_intel  — Vzaar deep profile via v.vzaar.com
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def vzaar_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://v.vzaar.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | vzaar", " - vzaar")
        if not title:
            return ModuleResult()
        snippet = f"Vzaar deep: {title} ({h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="vzaar_deep_intel",
            title=f"Vzaar (v): {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "vzaar", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

