"""Creative platform arms — art, music, writing, and creator economy platforms.

Checks profiles on platforms used by artists, musicians, writers, and content creators.
All use og:title extraction to get real display names and confirm profile existence.
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_OG = re.compile(
    r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
    r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
    re.I
)
_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = _OG.search(html)
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


def _make(source, platform, h, url, title, evidence="profile_page"):
    return Finding(
        kind="account", source=source,
        title=f"{platform.replace('_', ' ').title()}: {h}",
        url=url,
        snippet=f"{platform} profile: {title}",
        evidence=evidence, tier=1,
        data={"class": "account", "platform": platform, "value": h,
              "url": url, "display_name": title,
              "real_name": title if " " in title else ""},
    )


async def vsco_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://vsco.co/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | VSCO", " - VSCO")
        if not title or title.lower() in ("vsco", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("vsco_intel", "vsco", h, f"https://vsco.co/{h}", title)])
    except Exception:
        return ModuleResult()

async def deviantart_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.deviantart.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on DeviantArt", " | DeviantArt")
        if not title or title.lower() in ("deviantart", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("deviantart_intel", "deviantart", h, url, title)])
    except Exception:
        return ModuleResult()

async def artstation_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.artstation.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - ArtStation", " | ArtStation")
        if not title or title.lower() in ("artstation", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("artstation_intel", "artstation", h, url, title)])
    except Exception:
        return ModuleResult()

async def behance_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.behance.net/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Behance", " | Behance")
        if not title or title.lower() in ("behance", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("behance_intel", "behance", h, url, title)])
    except Exception:
        return ModuleResult()

async def dribbble_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://dribbble.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Dribbble", " on Dribbble")
        if not title or title.lower() in ("dribbble", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("dribbble_intel", "dribbble", h, url, title)])
    except Exception:
        return ModuleResult()

async def redbubble_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.redbubble.com/people/{h}/explore"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "'s Artist Shop | Redbubble", " | Redbubble")
        if not title or title.lower() in ("redbubble", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("redbubble_intel", "redbubble", h, url, title)])
    except Exception:
        return ModuleResult()

async def patreon_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.patreon.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Patreon", " creating ", " are creating ")
        if not title or title.lower() in ("patreon", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("patreon_intel", "patreon", h, url, title)])
    except Exception:
        return ModuleResult()

async def ko_fi_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://ko-fi.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Ko-fi", "Support  on Ko-fi!")
        if not title or title.lower() in ("ko-fi", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("ko_fi_intel", "ko_fi", h, url, title)])
    except Exception:
        return ModuleResult()

async def gumroad_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://gumroad.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Gumroad", " | Gumroad")
        if not title or title.lower() in ("gumroad", "discover"):
            return ModuleResult()
        return ModuleResult(findings=[_make("gumroad_intel", "gumroad", h, url, title)])
    except Exception:
        return ModuleResult()

async def soundcloud_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://soundcloud.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Free Listening on SoundCloud", " on SoundCloud")
        if not title or title.lower() in ("soundcloud", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("soundcloud_deep_intel", "soundcloud", h, url, title)])
    except Exception:
        return ModuleResult()

async def bandlab_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://www.bandlab.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - BandLab", " | BandLab")
        if not title or title.lower() in ("bandlab", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("bandlab_intel", "bandlab", h, url, title)])
    except Exception:
        return ModuleResult()

async def musescore_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://musescore.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | MuseScore.com", " on MuseScore")
        if not title or title.lower() in ("musescore", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("musescore_intel", "musescore", h, url, title)])
    except Exception:
        return ModuleResult()

async def substack_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.substack.com"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Substack", " - Substack")
        if not title or title.lower() in ("substack", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("substack_intel", "substack", h, url, title)])
    except Exception:
        return ModuleResult()

async def ghost_blog_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.ghost.io"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " - Ghost", " | Ghost")
        if not title or title.lower() in ("ghost", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("ghost_blog_intel", "ghost_blog", h, url, title)])
    except Exception:
        return ModuleResult()

async def linktree_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://linktr.ee/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Linktree", " - Linktree")
        if not title or title.lower() in ("linktree", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("linktree_intel", "linktree", h, url, title)])
    except Exception:
        return ModuleResult()

async def carrd_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        url = f"https://{h}.carrd.co"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Carrd", " - Carrd")
        if not title or title.lower() in ("carrd", ""):
            return ModuleResult()
        return ModuleResult(findings=[_make("carrd_intel", "carrd", h, url, title)])
    except Exception:
        return ModuleResult()

