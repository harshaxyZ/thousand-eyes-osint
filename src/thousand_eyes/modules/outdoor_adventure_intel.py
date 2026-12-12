"""Outdoor sports, climbing, hiking, skiing, and adventure community intelligence — 15 arms.

Covers climbing platforms (Mountain Project, theCrag, Gripped), mountaineering
(SummitPost, Peakbagger, Bivouac), hiking/GPS (Hikr, Gaia GPS, Outdooractive),
gear/retail communities (REI, Backcountry), snow sports (Snowbrains, Powder),
and water/multi-sport (Surfline, REI Trailhead).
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
# 1. mountain_project_intel
# ---------------------------------------------------------------------------
async def mountain_project_intel(client: Client, seed: str) -> ModuleResult:
    """Mountain Project climber/route profile."""
    h = _h(seed)
    url = f"https://www.mountainproject.com/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Mountain Project")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mountain_project_intel",
            title=f"Mountain Project: {og}",
            url=url, snippet=f"Mountain Project climber: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "mountain_project", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. theCrag_intel
# ---------------------------------------------------------------------------
async def theCrag_intel(client: Client, seed: str) -> ModuleResult:
    """theCrag.com climber profile."""
    h = _h(seed)
    url = f"https://www.thecrag.com/climber/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="theCrag_intel",
            title=f"theCrag: {og}",
            url=url, snippet=f"theCrag climber: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "thecrag", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. summit_post_intel
# ---------------------------------------------------------------------------
async def summit_post_intel(client: Client, seed: str) -> ModuleResult:
    """SummitPost mountaineer profile."""
    h = _h(seed)
    url = f"https://www.summitpost.org/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="summit_post_intel",
            title=f"SummitPost: {og}",
            url=url, snippet=f"SummitPost mountaineer: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "summitpost", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. peakbagger_deep_intel
# ---------------------------------------------------------------------------
async def peakbagger_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Peakbagger.com climber profile."""
    h = _h(seed)
    url = f"https://www.peakbagger.com/climber/climber.aspx?cid={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="peakbagger_deep_intel",
            title=f"Peakbagger: {og}",
            url=url, snippet=f"Peakbagger climber: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "peakbagger", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. hikr_org_intel
# ---------------------------------------------------------------------------
async def hikr_org_intel(client: Client, seed: str) -> ModuleResult:
    """Hikr.org hiking trails user profile."""
    h = _h(seed)
    url = f"https://www.hikr.org/user/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="hikr_org_intel",
            title=f"Hikr.org: {og}",
            url=url, snippet=f"Hikr.org hiking trails user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "hikr_org", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. gaiagps_intel
# ---------------------------------------------------------------------------
async def gaiagps_intel(client: Client, seed: str) -> ModuleResult:
    """Gaia GPS tracks/trails profile."""
    h = _h(seed)
    url = f"https://www.gaiagps.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gaiagps_intel",
            title=f"Gaia GPS: {og}",
            url=url, snippet=f"Gaia GPS user: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "gaiagps", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. outdooractive_intel
# ---------------------------------------------------------------------------
async def outdooractive_intel(client: Client, seed: str) -> ModuleResult:
    """Outdooractive author/guide profile."""
    h = _h(seed)
    url = f"https://www.outdooractive.com/en/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Outdooractive")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="outdooractive_intel",
            title=f"Outdooractive: {og}",
            url=url, snippet=f"Outdooractive profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "outdooractive", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. trailhead_intel
# ---------------------------------------------------------------------------
async def trailhead_intel(client: Client, seed: str) -> ModuleResult:
    """REI Trailhead community author profile."""
    h = _h(seed)
    url = f"https://www.rei.com/blog/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="trailhead_intel",
            title=f"REI Trailhead: {og}",
            url=url, snippet=f"REI Trailhead community author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "trailhead", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. backcountry_intel
# ---------------------------------------------------------------------------
async def backcountry_intel(client: Client, seed: str) -> ModuleResult:
    """Backcountry.com gear review contributor profile."""
    h = _h(seed)
    url = f"https://www.backcountry.com/explore/contributor/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="backcountry_intel",
            title=f"Backcountry: {og}",
            url=url, snippet=f"Backcountry.com contributor: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "backcountry", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. rei_intel
# ---------------------------------------------------------------------------
async def rei_intel(client: Client, seed: str) -> ModuleResult:
    """REI expert advice blog contributor."""
    h = _h(seed)
    url = f"https://www.rei.com/blog/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | REI Co-op")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rei_intel",
            title=f"REI Co-op: {og}",
            url=url, snippet=f"REI expert advice contributor: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "rei", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. bivouac_intel
# ---------------------------------------------------------------------------
async def bivouac_intel(client: Client, seed: str) -> ModuleResult:
    """Bivouac.com mountaineering route/mountain profile."""
    h = _h(seed)
    url = f"https://www.bivouac.com/MountPage.aspx?Mnt={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bivouac_intel",
            title=f"Bivouac: {og}",
            url=url, snippet=f"Bivouac.com mountaineering: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bivouac", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. snowbrains_intel
# ---------------------------------------------------------------------------
async def snowbrains_intel(client: Client, seed: str) -> ModuleResult:
    """Snowbrains skiing/snow sports author profile."""
    h = _h(seed)
    url = f"https://snowbrains.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="snowbrains_intel",
            title=f"Snowbrains: {og}",
            url=url, snippet=f"Snowbrains skiing author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "snowbrains", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. powder_intel
# ---------------------------------------------------------------------------
async def powder_intel(client: Client, seed: str) -> ModuleResult:
    """Powder Magazine ski/snow author profile."""
    h = _h(seed)
    url = f"https://www.powder.com/authors/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="powder_intel",
            title=f"Powder Magazine: {og}",
            url=url, snippet=f"Powder Magazine ski author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "powder", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. surfline_intel
# ---------------------------------------------------------------------------
async def surfline_intel(client: Client, seed: str) -> ModuleResult:
    """Surfline surf news/conditions author profile."""
    h = _h(seed)
    url = f"https://www.surfline.com/surf-news/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="surfline_intel",
            title=f"Surfline: {og}",
            url=url, snippet=f"Surfline surf author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "surfline", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. gripped_intel
# ---------------------------------------------------------------------------
async def gripped_intel(client: Client, seed: str) -> ModuleResult:
    """Gripped climbing magazine author profile."""
    h = _h(seed)
    url = f"https://gripped.com/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gripped_intel",
            title=f"Gripped: {og}",
            url=url, snippet=f"Gripped climbing magazine author: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "gripped", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()
