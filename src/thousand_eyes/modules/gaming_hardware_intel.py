"""Gaming hardware, peripheral, and gaming community platform arms."""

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


async def razer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Razer (gaming peripherals) community profile."""
        h = _h(seed)
        url = f"https://insider.razer.com/member/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Razer Insider", " - Razer")
        if not og:
            return ModuleResult()
        snippet = f"Razer Insider: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="razer_intel",
            title=f"Razer: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "razer", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def logitech_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Logitech G gaming community profile."""
        h = _h(seed)
        url = f"https://community.logitech.com/members/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Logitech Community", " - Logitech")
        if not og:
            return ModuleResult()
        snippet = f"Logitech Community: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="logitech_intel",
            title=f"Logitech: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "logitech", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def corsair_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Corsair community forum profile."""
        h = _h(seed)
        url = f"https://forum.corsair.com/u/{h}"
        r = await client.get(url, headers={"Accept": "application/json", **_UA})
        if r.status_code == 200:
            d = r.json() or {}
            user = d.get("user") or {}
            name = user.get("name") or h
            username = user.get("username") or h
            post_count = user.get("post_count") or 0
            trust_level = user.get("trust_level") or 0
            url_profile = f"https://forum.corsair.com/u/{username}"
            snippet = f"Corsair Forum: {name or username}"
            if post_count:
                snippet += f" — {post_count} posts"
            return ModuleResult(findings=[Finding(
                kind="account", source="corsair_intel",
                title=f"Corsair: {name or username}",
                url=url_profile, snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "corsair", "value": h,
                      "url": url_profile, "display_name": name or username,
                      "post_count": post_count},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()

async def asus_rog_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ASUS ROG (Republic of Gamers) community profile."""
        h = _h(seed)
        url = f"https://rog.asus.com/forum/member.php?username={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | ROG - Republic of Gamers", " | ASUS ROG")
        if not og:
            return ModuleResult()
        snippet = f"ASUS ROG: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="asus_rog_intel",
            title=f"ASUS ROG: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "asus_rog", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def nvidia_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """NVIDIA developer/community profile."""
        h = _h(seed)
        url = f"https://forums.developer.nvidia.com/u/{h}"
        r = await client.get(url, headers={"Accept": "application/json", **_UA})
        if r.status_code == 200:
            d = r.json() or {}
            user = d.get("user") or {}
            name = user.get("name") or h
            username = user.get("username") or h
            post_count = user.get("post_count") or 0
            url_profile = f"https://forums.developer.nvidia.com/u/{username}"
            snippet = f"NVIDIA Developer: {name or username}"
            if post_count:
                snippet += f" — {post_count} posts"
            return ModuleResult(findings=[Finding(
                kind="account", source="nvidia_intel",
                title=f"NVIDIA: {name or username}",
                url=url_profile, snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "nvidia", "value": h,
                      "url": url_profile, "display_name": name or username,
                      "post_count": post_count},
            )])
        return ModuleResult()
    except Exception:
        return ModuleResult()

async def amd_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AMD community profile."""
        h = _h(seed)
        url = f"https://community.amd.com/t5/user/viewprofilepage/user-id/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | AMD Community", " - AMD")
        if not og:
            return ModuleResult()
        snippet = f"AMD Community: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="amd_intel",
            title=f"AMD: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "amd", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def steelseries_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SteelSeries GG community profile."""
        h = _h(seed)
        url = f"https://gg.steelseries.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | SteelSeries", " - SteelSeries GG")
        if not og:
            return ModuleResult()
        snippet = f"SteelSeries GG: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="steelseries_intel",
            title=f"SteelSeries: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "steelseries", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def pcmasterrace_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PC Part Picker public user profile."""
        h = _h(seed)
        url = f"https://pcpartpicker.com/user/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - PCPartPicker", "| PCPartPicker")
        if not og:
            return ModuleResult()
        # Extract build count
        build_m = re.search(r'(\d+)\s+completed\s+build', r.text, re.I)
        builds = int(build_m.group(1)) if build_m else 0
        snippet = f"PCPartPicker: {og}"
        if builds:
            snippet += f" — {builds} build(s)"
        return ModuleResult(findings=[Finding(
            kind="account", source="pcmasterrace_intel",
            title=f"PCPartPicker: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pcpartpicker", "value": h,
                  "url": url, "display_name": og, "builds": builds},
        )])
    except Exception:
        return ModuleResult()

async def twitch_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Twitch streamer profile (og:title)."""
        h = _h(seed)
        url = f"https://www.twitch.tv/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Twitch", "- Twitch")
        if not og or og.lower() in ("twitch", ""):
            return ModuleResult()
        # Extract follower count
        follower_m = re.search(r'"followers"\s*:\s*(\d+)', r.text)
        followers = int(follower_m.group(1)) if follower_m else 0
        snippet = f"Twitch: {og}"
        if followers:
            snippet += f" — {followers:,} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="twitch_intel",
            title=f"Twitch: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "twitch", "value": h,
                  "url": url, "display_name": og, "followers": followers},
        )])
    except Exception:
        return ModuleResult()

async def discord_lookup_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Discord user lookup via public servers (read-only lookup)."""
        h = _h(seed)
        # Discord doesn't expose public user profiles directly
        # Check discord.bio which aggregates public Discord profiles
        r = await client.get(
            f"https://discords.com/bio/api/user/{h}",
            headers={"Accept": "application/json", **_UA}
        )
        if r.status_code == 200:
            d = r.json() or {}
            user = d.get("user") or {}
            username = user.get("username") or h
            discriminator = user.get("discriminator") or ""
            bio = (user.get("description") or "")[:120]
            url = f"https://discords.com/bio/profile/{h}"
            display = f"{username}#{discriminator}" if discriminator else username
            snippet = f"Discord: {display}"
            if bio:
                snippet += f" — {bio[:80]}"
            return ModuleResult(findings=[Finding(
                kind="account", source="discord_lookup_intel",
                title=f"Discord: {display}",
                url=url, snippet=snippet,
                evidence="profile_page", tier=1,
                data={"class": "account", "platform": "discord", "value": h,
                      "url": url, "display_name": display, "bio": bio},
            )])
        # Fallback: discord.gg profile
        url2 = f"https://discord.gg/{h}"
        r2 = await client.get(url2, headers=_UA)
        if r2.status_code != 200 or len(r2.text) < 500:
            return ModuleResult()
        og = _strip(_og(r2.text), " — Discord", "| Discord")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="discord_lookup_intel",
            title=f"Discord: {og}",
            url=url2, snippet=f"Discord: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "discord", "value": h,
                  "url": url2, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def xbox_live_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Xbox Live gamertag profile."""
        h = _h(seed)
        url = f"https://xboxgamertag.com/search/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Xbox Gamertag", " | Xbox")
        if not og:
            return ModuleResult()
        snippet = f"Xbox: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="xbox_live_intel",
            title=f"Xbox Live: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "xbox", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def psn_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PlayStation Network profile."""
        h = _h(seed)
        url = f"https://psnprofiles.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - PSNProfiles.com", "• PSNProfiles.com")
        if not og:
            return ModuleResult()
        # Extract trophy count
        trophy_m = re.search(r'(\d+)\s*trophies', r.text, re.I)
        trophies = int(trophy_m.group(1)) if trophy_m else 0
        snippet = f"PSN: {og}"
        if trophies:
            snippet += f" — {trophies:,} trophies"
        return ModuleResult(findings=[Finding(
            kind="account", source="psn_intel",
            title=f"PSN: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "psn", "value": h,
                  "url": url, "display_name": og, "trophies": trophies},
        )])
    except Exception:
        return ModuleResult()

async def nintendo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Nintendo/Switch online profile search."""
        h = _h(seed)
        url = f"https://www.nintendo.com/en-US/switch/online/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Nintendo", " - Nintendo")
        if not og:
            return ModuleResult()
        snippet = f"Nintendo: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="nintendo_intel",
            title=f"Nintendo: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "nintendo", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def gog_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """GOG.com game library profile."""
        h = _h(seed)
        url = f"https://www.gog.com/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | GOG.com", " - GOG")
        if not og or og.lower() in ("gog.com", ""):
            return ModuleResult()
        snippet = f"GOG: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="gog_intel",
            title=f"GOG: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gog", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

