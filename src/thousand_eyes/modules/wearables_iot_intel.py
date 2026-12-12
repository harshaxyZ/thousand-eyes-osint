"""Wearables, IoT and smart home platform intelligence — 15 arms.

Covers Home Assistant community (Discourse JSON), Hubitat, OpenHAB,
Hackaday.io (JSON API), SmartThings, Ring, Nest, Wyze, Particle and more.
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
# 1. smartthings_intel  — Samsung SmartThings account check
# ---------------------------------------------------------------------------
async def smartthings_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://account.smartthings.com/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code not in (200, 302, 403):
            return ModuleResult()
        snippet = f"SmartThings: possible account for {h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="smartthings_intel",
            title=f"SmartThings: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "smartthings", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 2. home_assistant_intel  — Home Assistant community (Discourse JSON API)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def home_assistant_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://community.home-assistant.io/u/{h}.json",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        username = user.get("username") or h
        name = user.get("name") or ""
        post_count = user.get("post_count") or 0
        topics_count = user.get("topic_count") or 0
        bio = user.get("bio_excerpt") or ""
        url = f"https://community.home-assistant.io/u/{username}"
        snippet = f"Home Assistant Community: {username}"
        if name:
            snippet += f" ({name})"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="home_assistant_intel",
            title=f"Home Assistant: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "home_assistant", "value": h,
                  "url": url, "display_name": username, "real_name": name,
                  "post_count": post_count},
        )])


    # ---------------------------------------------------------------------------
    # 3. hackaday_io_intel  — Hackaday.io JSON API (followers + projects)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def hackaday_io_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://hackaday.io/api/v3/users/{h}",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("id"):
            return ModuleResult()
        username = d.get("username") or h
        screen_name = d.get("screen_name") or ""
        followers = d.get("followers") or 0
        following = d.get("following") or 0
        projects = d.get("projects") or 0
        url = d.get("url") or f"https://hackaday.io/{username}"
        snippet = f"Hackaday.io: {screen_name or username}"
        if projects:
            snippet += f" — {projects} projects"
        if followers:
            snippet += f", {followers} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="hackaday_io_intel",
            title=f"Hackaday.io: {screen_name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hackaday_io", "value": h,
                  "url": url, "display_name": username,
                  "followers": followers, "projects": projects},
        )])


    # ---------------------------------------------------------------------------
    # 4. wyzecam_intel  — Wyze community (Discourse JSON API)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def wyzecam_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://community.wyze.com/u/{h}.json",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        username = user.get("username") or h
        name = user.get("name") or ""
        post_count = user.get("post_count") or 0
        url = f"https://community.wyze.com/u/{username}"
        snippet = f"Wyze Community: {username}"
        if name:
            snippet += f" ({name})"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="wyzecam_intel",
            title=f"Wyze Community: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wyze", "value": h,
                  "url": url, "display_name": username, "real_name": name,
                  "post_count": post_count},
        )])


    # ---------------------------------------------------------------------------
    # 5. arlo_intel  — Arlo smart camera community
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def arlo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://community.arlo.com/t5/user/viewprofilepage/user-id/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Arlo", " - Arlo")
        if not title:
            return ModuleResult()
        snippet = f"Arlo Community: {title} ({h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="arlo_intel",
            title=f"Arlo Community: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "arlo", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 6. ring_intel  — Ring security community
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def ring_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://community.ring.com/t5/user/viewprofilepage/user-id/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Ring", " - Ring")
        if not title:
            return ModuleResult()
        snippet = f"Ring Community: {title} ({h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="ring_intel",
            title=f"Ring Community: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "ring", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 7. nest_intel  — Google Nest community
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def nest_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.googlenestcommunity.com/t5/user/viewprofilepage/user-id/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Google Nest Community", " - Google Nest Community")
        if not title:
            return ModuleResult()
        snippet = f"Google Nest Community: {title} ({h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="nest_intel",
            title=f"Google Nest: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "nest", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 8. hubitat_intel  — Hubitat community (Discourse JSON API)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def hubitat_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://community.hubitat.com/u/{h}.json",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        username = user.get("username") or h
        name = user.get("name") or ""
        post_count = user.get("post_count") or 0
        url = f"https://community.hubitat.com/u/{username}"
        snippet = f"Hubitat Community: {username}"
        if name:
            snippet += f" ({name})"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="hubitat_intel",
            title=f"Hubitat: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "hubitat", "value": h,
                  "url": url, "display_name": username, "real_name": name,
                  "post_count": post_count},
        )])


    # ---------------------------------------------------------------------------
    # 9. openhab_intel  — OpenHAB community (Discourse JSON API)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def openhab_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://community.openhab.org/u/{h}.json",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        username = user.get("username") or h
        name = user.get("name") or ""
        post_count = user.get("post_count") or 0
        url = f"https://community.openhab.org/u/{username}"
        snippet = f"OpenHAB Community: {username}"
        if name:
            snippet += f" ({name})"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="openhab_intel",
            title=f"OpenHAB: {name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "openhab", "value": h,
                  "url": url, "display_name": username, "real_name": name,
                  "post_count": post_count},
        )])


    # ---------------------------------------------------------------------------
    # 10. apple_homekit_intel  — Apple HomeKit community check
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def apple_homekit_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://homekit.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code not in (200, 301, 302):
            return ModuleResult()
        title = _strip(_og(r.text), " | HomeKit", " - HomeKit")
        if not title:
            return ModuleResult()
        snippet = f"HomeKit: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="apple_homekit_intel",
            title=f"HomeKit: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "homekit", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 11. samsung_connect_intel  — Samsung Connect community check
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def samsung_connect_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.samsung.com/us/account/people/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Samsung", " - Samsung")
        if not title:
            return ModuleResult()
        snippet = f"Samsung Connect: {title} ({h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="samsung_connect_intel",
            title=f"Samsung Connect: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "samsung_connect", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 12. philips_hue_intel  — Philips Hue developer community
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def philips_hue_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://developers.meethue.com/users/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _strip(_og(r.text), " | Philips Hue", " - Philips Hue",
                       " | Hue Developer Program", " - Hue Developer Program")
        if not title:
            return ModuleResult()
        snippet = f"Philips Hue Dev: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="philips_hue_intel",
            title=f"Philips Hue Dev: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "philips_hue", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 13. vera_intel  — Vera smart home community
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def vera_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://community.ezlo.com/u/{h}.json"
        r = await client.get(url, headers={"Accept": "application/json"})
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        username = user.get("username") or h
        name = user.get("name") or ""
        post_count = user.get("post_count") or 0
        url_profile = f"https://community.ezlo.com/u/{username}"
        snippet = f"Vera/Ezlo Community: {username}"
        if name:
            snippet += f" ({name})"
        if post_count:
            snippet += f" — {post_count} posts"
        return ModuleResult(findings=[Finding(
            kind="account", source="vera_intel",
            title=f"Vera/Ezlo: {name or username}",
            url=url_profile, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vera", "value": h,
                  "url": url_profile, "display_name": username},
        )])


    # ---------------------------------------------------------------------------
    # 14. wink_intel  — Wink smart home community
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def wink_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.wink.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code not in (200, 301, 302):
            return ModuleResult()
        title = _strip(_og(r.text), " | Wink", " - Wink")
        if not title:
            return ModuleResult()
        snippet = f"Wink: {title} (@{h})"
        return ModuleResult(findings=[Finding(
            kind="account", source="wink_intel",
            title=f"Wink: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=3,
            data={"class": "account", "platform": "wink", "value": h, "url": url},
        )])


    # ---------------------------------------------------------------------------
    # 15. particle_intel  — Particle IoT platform JSON
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def particle_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(
            f"https://api.particle.io/v1/users/{h}",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if not d.get("ok") and not d.get("username"):
            return ModuleResult()
        username = d.get("username") or h
        full_name = d.get("full_name") or d.get("name") or ""
        url = f"https://community.particle.io/u/{username}"
        snippet = f"Particle IoT: {username}"
        if full_name:
            snippet += f" ({full_name})"
        return ModuleResult(findings=[Finding(
            kind="account", source="particle_intel",
            title=f"Particle IoT: {full_name or username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "particle", "value": h,
                  "url": url, "display_name": username, "real_name": full_name},
        )])
    except Exception:
        return ModuleResult()

