"""Instagram and TikTok deep intelligence — public scraping + alt video platforms.

Covers Instagram follower/bio extraction, TikTok bio scraping, Snapchat public stories,
VSCO, BeReal, Threads, Likee, Triller, Byte, Clubhouse, Twitter Spaces, AudioSpace.
All arms are keyless.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
_MOB = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                  "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148",
    "Accept-Language": "en-US,en;q=0.9",
}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _og_desc(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:description["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. instagram_web_intel
# ---------------------------------------------------------------------------
async def instagram_web_intel(client: Client, seed: str) -> ModuleResult:
    """Instagram public profile: og:title full name + follower count from og:description."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.instagram.com/{h}/"
    try:
        r = await client.get(url, headers=_MOB)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        # og:title: "Full Name (@handle) • Instagram photos and videos"
        name = _strip(og, " • Instagram photos and videos", " • Instagram")
        name = re.sub(r"\s*\(@[^)]+\)\s*$", "", name).strip()
        if not name or name.lower() == h:
            return ModuleResult()
        desc = _og_desc(r.text)
        follower_m = re.search(r"([\d,.]+[KMk]?)\s*Followers?", desc, re.I)
        followers = follower_m.group(1) if follower_m else ""
        snippet = f"Instagram: {name}"
        if followers:
            snippet += f" — {followers} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="instagram_web_intel",
            title=f"Instagram: @{h} — {name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "instagram", "value": h,
                  "url": url, "display_name": name, "followers": followers},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. instagram_stories_intel
# ---------------------------------------------------------------------------
async def instagram_stories_intel(client: Client, seed: str) -> ModuleResult:
    """Instagram stories/highlights highlight count check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.instagram.com/{h}/?__a=1&__d=dis"
    try:
        r = await client.get(url, headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
        })
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        user = d.get("graphql", {}).get("user") or d.get("data", {}).get("user") or {}
        full_name = user.get("full_name") or ""
        bio = user.get("biography") or ""
        followers = user.get("edge_followed_by", {}).get("count") or 0
        if not full_name:
            return ModuleResult()
        ig_url = f"https://www.instagram.com/{h}/"
        snippet = f"Instagram JSON: {full_name}"
        if followers:
            snippet += f" — {followers:,} followers"
        if bio:
            snippet += f" | bio: {bio[:80]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="instagram_stories_intel",
            title=f"Instagram API: @{h} — {full_name}",
            url=ig_url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "instagram", "value": h,
                  "url": ig_url, "display_name": full_name,
                  "followers": str(followers), "bio": bio[:200]},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. tiktok_web_intel
# ---------------------------------------------------------------------------
async def tiktok_web_intel(client: Client, seed: str) -> ModuleResult:
    """TikTok: og:title display name + follower count extraction."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.tiktok.com/@{h}"
    try:
        r = await client.get(url, headers=_MOB)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        # og:title: "Display Name (@handle) | TikTok"
        name = _strip(og, " | TikTok")
        name = re.sub(r"\s*\(@[^)]+\)\s*$", "", name).strip()
        if not name or name.lower() == h:
            return ModuleResult()
        desc = _og_desc(r.text)
        follower_m = re.search(r"([\d,.]+[KMk]?)\s*Followers?", desc, re.I)
        followers = follower_m.group(1) if follower_m else ""
        snippet = f"TikTok: {name}"
        if followers:
            snippet += f" — {followers} followers"
        return ModuleResult(findings=[Finding(
            kind="account", source="tiktok_web_intel",
            title=f"TikTok: @{h} — {name}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tiktok", "value": h,
                  "url": url, "display_name": name, "followers": followers},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. tiktok_bio_intel
# ---------------------------------------------------------------------------
async def tiktok_bio_intel(client: Client, seed: str) -> ModuleResult:
    """TikTok bio extraction via og:description."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.tiktok.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        desc = _og_desc(r.text)
        if not desc or h.lower() not in r.text.lower():
            return ModuleResult()
        tt_url = f"https://www.tiktok.com/@{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="tiktok_bio_intel",
            title=f"TikTok bio: @{h}",
            url=tt_url,
            snippet=f"TikTok og:description: {desc[:200]}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "tiktok", "value": h,
                  "url": tt_url, "bio": desc[:300]},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. snapchat_public_intel
# ---------------------------------------------------------------------------
async def snapchat_public_intel(client: Client, seed: str) -> ModuleResult:
    """Snapchat public story: https://story.snapchat.com/@{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://story.snapchat.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " on Snapchat", " | Snapchat")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="snapchat_public_intel",
            title=f"Snapchat: @{h} — {name}",
            url=url,
            snippet=f"Snapchat public story; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "snapchat", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. vsco_intel
# ---------------------------------------------------------------------------
async def vsco_intel(client: Client, seed: str) -> ModuleResult:
    """VSCO grid: https://vsco.co/{handle}/gallery"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://vsco.co/{h}/gallery"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " | VSCO", " - VSCO")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vsco_intel",
            title=f"VSCO: {h} — {name}",
            url=url,
            snippet=f"VSCO photo grid; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vsco", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. BeReal_intel
# ---------------------------------------------------------------------------
async def BeReal_intel(client: Client, seed: str) -> ModuleResult:
    """BeReal profile check via public og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://bereal.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " on BeReal", " - BeReal")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="BeReal_intel",
            title=f"BeReal: {h} — {name}",
            url=url,
            snippet=f"BeReal profile; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "bereal", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. instagram_reel_intel
# ---------------------------------------------------------------------------
async def instagram_reel_intel(client: Client, seed: str) -> ModuleResult:
    """Instagram Reels presence via reels page check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.instagram.com/{h}/reels/"
    try:
        r = await client.get(url, headers=_MOB)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " • Instagram photos and videos", " • Instagram Reels")
        name = re.sub(r"\s*\(@[^)]+\)\s*$", "", name).strip()
        if not name or name.lower() == h:
            return ModuleResult()
        ig_url = f"https://www.instagram.com/{h}/"
        return ModuleResult(findings=[Finding(
            kind="account", source="instagram_reel_intel",
            title=f"Instagram Reels: @{h} — {name}",
            url=url,
            snippet=f"Instagram Reels page exists for @{h}; display name: {name}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "instagram", "value": h,
                  "url": ig_url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. threads_intel
# ---------------------------------------------------------------------------
async def threads_intel(client: Client, seed: str) -> ModuleResult:
    """Threads.net: https://www.threads.net/@{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.threads.net/@{h}"
    try:
        r = await client.get(url, headers=_MOB)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " on Threads", " - Threads")
        name = re.sub(r"\s*\(@[^)]+\)\s*$", "", name).strip()
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="threads_intel",
            title=f"Threads: @{h} — {name}",
            url=url,
            snippet=f"Threads.net account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "threads", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. likee_intel
# ---------------------------------------------------------------------------
async def likee_intel(client: Client, seed: str) -> ModuleResult:
    """Likee: https://likee.video/@{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://likee.video/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Likee", " | Likee")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="likee_intel",
            title=f"Likee: @{h} — {name}",
            url=url,
            snippet=f"Likee video account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "likee", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. triller_intel
# ---------------------------------------------------------------------------
async def triller_intel(client: Client, seed: str) -> ModuleResult:
    """Triller: https://triller.co/@{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://triller.co/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Triller", " | Triller")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="triller_intel",
            title=f"Triller: @{h} — {name}",
            url=url,
            snippet=f"Triller video account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "triller", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. byte_intel
# ---------------------------------------------------------------------------
async def byte_intel(client: Client, seed: str) -> ModuleResult:
    """Byte (video app): https://byte.co/{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://byte.co/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " - Byte", " | Byte")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="byte_intel",
            title=f"Byte: {h} — {name}",
            url=url,
            snippet=f"Byte short-video account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "byte", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. clubhouse_intel
# ---------------------------------------------------------------------------
async def clubhouse_intel(client: Client, seed: str) -> ModuleResult:
    """Clubhouse: https://www.joinclubhouse.com/@{handle}"""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.joinclubhouse.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        name = _strip(og, " — Clubhouse", " - Clubhouse", f" (@{h})")
        if not name or name.lower() == h:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="clubhouse_intel",
            title=f"Clubhouse: @{h} — {name}",
            url=url,
            snippet=f"Clubhouse audio-social account; display name: {name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "clubhouse", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. twitter_spaces_intel
# ---------------------------------------------------------------------------
async def twitter_spaces_intel(client: Client, seed: str) -> ModuleResult:
    """Twitter Spaces host history via Space search endpoint."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    # Twitter Spaces doesn't have a fully public API without auth,
    # but the user profile page shows Spaces badge
    url = f"https://twitter.com/{h}"
    try:
        r = await client.get(url, headers=_MOB)
        if r.status_code != 200:
            return ModuleResult()
        # Look for Spaces-related signals in the page
        spaces_m = re.search(r"twitter\.com/i/spaces/([A-Za-z0-9]+)", r.text)
        if not spaces_m:
            return ModuleResult()
        space_id = spaces_m.group(1)
        space_url = f"https://twitter.com/i/spaces/{space_id}"
        tw_url = f"https://twitter.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="twitter_spaces_intel",
            title=f"Twitter Spaces host: @{h}",
            url=space_url,
            snippet=f"@{h} has hosted Twitter Spaces (space ID: {space_id})",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "twitter", "value": h,
                  "url": tw_url, "space_id": space_id},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. audiospace_intel
# ---------------------------------------------------------------------------
async def audiospace_intel(client: Client, seed: str) -> ModuleResult:
    """AudioSpace.com record check for Twitter Spaces archives."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://audiospace.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        og = _og(r.text)
        if not og or h.lower() not in r.text.lower():
            return ModuleResult()
        name = _strip(og, " - AudioSpace", " | AudioSpace")
        tw_url = f"https://twitter.com/{h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="audiospace_intel",
            title=f"AudioSpace: @{h}" + (f" — {name}" if name and name.lower() != h else ""),
            url=url,
            snippet=f"AudioSpace record for @{h}" + (f"; name: {name}" if name else ""),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "twitter", "value": h,
                  "url": tw_url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()
