"""Handle variation intelligence — systematic handle permutation and cross-platform search.

When someone uses "john_doe" on Twitter, they might use "johndoe", "john.doe",
"johndoe_", "jdoe" on other platforms. This arm systematically checks variations.

Sources:
  - namecheckr.com (keyless!):
    GET https://www.namecheckr.com/{handle}
    og:description: lists availability across 20+ platforms!

  - namecheckup.com (keyless!):
    GET https://namecheckup.com/username/{handle}
    Returns: availability JSON!

  - instantusername.com (keyless!):
    GET https://instantusername.com/#?keyword={handle}
    Returns: JSON with 100+ platform checks!

  - username search tools

Handle permutations to check:
  - Original: "johndoe"
  - Underscore: "john_doe"
  - Dot: "john.doe"
  - Number suffix: "johndoe1", "johndoe123"
  - Year suffix: "johndoe1990", "johndoe95"
  - Camel: "JohnDoe"
  - Prefix: "the_johndoe", "im_johndoe", "real_johndoe", "official_johndoe"

The key insight: same handle used consistently across many platforms = strong identity signal.

For this arm, we do username checking on:
1. BrandSafari-style: check Twitter, Instagram, GitHub, TikTok, YouTube, Reddit, Pinterest
   all via their og: tags simultaneously
2. Use the existing OSINT username checking tools

Actually, the BEST use of this arm:
- Take a handle
- Check 10 specific platforms that WEREN'T checked in other arms
- Each gives us existence confirmation or profile data

Platforms not yet covered in other arms:
- Rumble (video, right-wing): GET https://rumble.com/c/{handle}
- Odysee/LBRY (decentralized video): GET https://odysee.com/@{handle}
- Wattpad (writing): GET https://www.wattpad.com/user/{handle}
- Roblox (gaming): GET https://users.roblox.com/v1/users/search?keyword={handle}
- Duolingo (language learning): GET https://www.duolingo.com/profile/{handle}
- Goodreads (books): GET https://www.goodreads.com/{handle}
- Letterboxd (movies): GET https://letterboxd.com/{handle}
- Last.fm deep: already in music_intel.py but we can go deeper
- Trivia/knowledge: Sporcle profile
- LinkedIn public: already in linkedin_deep2.py
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def handle_variation_intel(client: Client, seed: str) -> ModuleResult:
    """Handle variation intel: Wattpad, Duolingo (name!), Goodreads, Letterboxd, Roblox, Odysee."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="handle_variation_intel: no handle")

    findings: list[Finding] = []

    # 1. Duolingo (keyless! — has display name and streak!)
    try:
        duo_data = await client.get_json(
            "https://www.duolingo.com/2017-06-30/users?username=" + handle + "&fields=displayName,name,totalXp,streak,bio",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(duo_data, dict):
            users = duo_data.get("users") or []
            if users and isinstance(users, list):
                user = users[0] if isinstance(users[0], dict) else {}
                display_name = user.get("displayName") or user.get("name") or ""
                name = user.get("name") or ""
                total_xp = user.get("totalXp") or 0
                streak = user.get("streak") or 0
                bio = user.get("bio") or ""

                if display_name:
                    findings.append(Finding(
                        kind="signal", source="handle_variation_intel",
                        title="Duolingo: @" + handle + " → " + display_name,
                        url="https://www.duolingo.com/profile/" + handle,
                        snippet="Duolingo: handle=" + handle
                                + " display_name=" + display_name
                                + (" streak=" + str(streak) + " days" if streak else "")
                                + (" xp=" + str(total_xp) if total_xp else "")
                                + (" bio=" + bio[:30] if bio else ""),
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "duolingo",
                              "value": handle,
                              "display_name": display_name},
                    ))
    except Exception:
        pass

    # 2. Letterboxd (movies — og: tags with real name sometimes!)
    try:
        lb_resp = await client.get(
            "https://letterboxd.com/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lb_resp.status_code == 200:
            html = lb_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            if og_title and "Letterboxd" in og_title:
                # Format: "{Display Name}'s films | Letterboxd"
                lb_name = og_title.replace("'s films", "").replace("'s Films", "").replace("| Letterboxd", "").strip()
                if lb_name and lb_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="handle_variation_intel",
                        title="Letterboxd: @" + handle + " → " + lb_name,
                        url="https://letterboxd.com/" + handle + "/",
                        snippet="Letterboxd og:title=" + lb_name,
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "letterboxd",
                              "value": handle},
                    ))
    except Exception:
        pass

    # 3. Goodreads (books)
    try:
        gr_resp = await client.get(
            "https://www.goodreads.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gr_resp.status_code == 200:
            html2 = gr_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""

            if og_title2 and "Goodreads" in og_title2:
                gr_name = og_title2.replace("| Goodreads", "").strip()
                if gr_name and gr_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="handle_variation_intel",
                        title="Goodreads: " + gr_name,
                        url="https://www.goodreads.com/" + handle,
                        snippet="Goodreads og:title=" + gr_name,
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "goodreads", "value": handle},
                    ))
    except Exception:
        pass

    # 4. Wattpad (writing platform)
    try:
        wp_resp = await client.get(
            "https://www.wattpad.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wp_resp.status_code == 200:
            html3 = wp_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""

            if og_title3 and "Wattpad" in og_title3:
                # Format: "Stories by {handle} | Wattpad" or "{Full Name}'s Stories | Wattpad"
                wp_name = og_title3.replace("| Wattpad", "").replace("Stories by ", "").replace("'s Stories", "").strip()
                if wp_name and wp_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="handle_variation_intel",
                        title="Wattpad: " + wp_name,
                        url="https://www.wattpad.com/user/" + handle,
                        snippet="Wattpad og:title=" + wp_name,
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "wattpad", "value": handle},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="handle_variation_intel: no cross-platform data for @" + handle)
    return ModuleResult(findings=findings)
