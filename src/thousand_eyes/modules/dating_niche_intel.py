"""Dating / social niche platform intelligence.

15 keyless og:title profile-presence checks across mainstream and niche
dating platforms. All arms use public endpoints only; no authentication
or API keys required.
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


def _finding(source: str, platform: str, h: str, url: str, display_name: str) -> Finding:
    return Finding(
        kind="account",
        source=source,
        title=f"{platform}: {display_name}" if display_name else f"{platform} profile",
        url=url,
        snippet=f"{platform} profile found for '{h}'" + (f": {display_name}" if display_name else ""),
        evidence="profile_page",
        tier=2,
        data={"class": "account", "platform": platform.lower().replace(" ", "_"),
              "value": h, "url": url},
    )


async def tinder_intel(client: Client, seed: str) -> ModuleResult:
    """Tinder profile presence via gotinder.com/@{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="tinder_intel: no handle")
    url = f"https://www.gotinder.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | Tinder", " - Tinder")
        if not display_name or display_name.lower() in ("tinder", "find your person"):
            return ModuleResult()
        return ModuleResult(findings=[_finding("tinder_intel", "Tinder", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def hinge_intel(client: Client, seed: str) -> ModuleResult:
    """Hinge profile presence via hinge.co/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="hinge_intel: no handle")
    url = f"https://hinge.co/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | Hinge", " - Hinge")
        if not display_name or display_name.lower() in ("hinge", "designed to be deleted"):
            return ModuleResult()
        return ModuleResult(findings=[_finding("hinge_intel", "Hinge", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def bumble_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Bumble profile presence via bumble.com/en/profile/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="bumble_deep_intel: no handle")
    url = f"https://bumble.com/en/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | Bumble", " - Bumble")
        if not display_name or "bumble" in display_name.lower()[:6]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("bumble_deep_intel", "Bumble", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def okcupid_intel(client: Client, seed: str) -> ModuleResult:
    """OKCupid profile presence via okcupid.com/profile/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="okcupid_intel: no handle")
    url = f"https://www.okcupid.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | OkCupid", " - OkCupid")
        if not display_name or "okcupid" in display_name.lower()[:8]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("okcupid_intel", "OKCupid", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def plenty_of_fish_intel(client: Client, seed: str) -> ModuleResult:
    """Plenty of Fish profile via pof.com/viewprofile.aspx og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="plenty_of_fish_intel: no handle")
    url = f"https://www.pof.com/viewprofile.aspx?profile_id={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " - POF", " | POF", " - Plenty of Fish", " | Plenty of Fish")
        if not display_name or "pof" in display_name.lower()[:3] or "plenty" in display_name.lower()[:6]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("plenty_of_fish_intel", "Plenty of Fish", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def grindr_intel(client: Client, seed: str) -> ModuleResult:
    """Grindr profile presence via grindr.com/u/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="grindr_intel: no handle")
    url = f"https://grindr.com/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | Grindr", " - Grindr")
        if not display_name or "grindr" in display_name.lower()[:6]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("grindr_intel", "Grindr", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def scruff_intel(client: Client, seed: str) -> ModuleResult:
    """SCRUFF profile presence via scruff.com/en/users/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="scruff_intel: no handle")
    url = f"https://www.scruff.com/en/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | SCRUFF", " - SCRUFF", " | Scruff", " - Scruff")
        if not display_name or "scruff" in display_name.lower()[:6]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("scruff_intel", "SCRUFF", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def her_app_intel(client: Client, seed: str) -> ModuleResult:
    """HER app profile presence via weareher.com/@{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="her_app_intel: no handle")
    url = f"https://weareher.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | HER", " - HER", " | Her", " - Her")
        if not display_name or display_name.lower() in ("her", "weareher"):
            return ModuleResult()
        return ModuleResult(findings=[_finding("her_app_intel", "HER", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def badoo_intel(client: Client, seed: str) -> ModuleResult:
    """Badoo profile presence via badoo.com/en/profile/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="badoo_intel: no handle")
    url = f"https://badoo.com/en/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | Badoo", " - Badoo")
        if not display_name or "badoo" in display_name.lower()[:5]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("badoo_intel", "Badoo", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def meetic_intel(client: Client, seed: str) -> ModuleResult:
    """Meetic (European dating) profile via meetic.com/en/profile/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="meetic_intel: no handle")
    url = f"https://www.meetic.com/en/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | Meetic", " - Meetic")
        if not display_name or "meetic" in display_name.lower()[:6]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("meetic_intel", "Meetic", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def match_intel(client: Client, seed: str) -> ModuleResult:
    """Match.com profile via match.com/profile/index.aspx?lid={h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="match_intel: no handle")
    url = f"https://www.match.com/profile/index.aspx?lid={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | Match", " - Match", " | Match.com", " - Match.com")
        if not display_name or "match" in display_name.lower()[:5]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("match_intel", "Match.com", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def zoosk_intel(client: Client, seed: str) -> ModuleResult:
    """Zoosk profile via zoosk.com/en-us/dating-site/dating-profiles/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="zoosk_intel: no handle")
    url = f"https://www.zoosk.com/en-us/dating-site/dating-profiles/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | Zoosk", " - Zoosk")
        if not display_name or "zoosk" in display_name.lower()[:5]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("zoosk_intel", "Zoosk", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def coffee_meets_bagel_intel(client: Client, seed: str) -> ModuleResult:
    """Coffee Meets Bagel profile via coffeemeetsbagel.com/profile/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="coffee_meets_bagel_intel: no handle")
    url = f"https://coffeemeetsbagel.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | Coffee Meets Bagel", " - Coffee Meets Bagel", " | CMB", " - CMB")
        if not display_name or "coffee" in display_name.lower()[:6]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("coffee_meets_bagel_intel", "Coffee Meets Bagel", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def eharmony_intel(client: Client, seed: str) -> ModuleResult:
    """eHarmony profile via eharmony.com/dating/member/profile/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="eharmony_intel: no handle")
    url = f"https://www.eharmony.com/dating/member/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | eHarmony", " - eHarmony")
        if not display_name or "eharmony" in display_name.lower()[:8]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("eharmony_intel", "eHarmony", h, url, display_name)])
    except Exception:
        return ModuleResult()


async def lovoo_intel(client: Client, seed: str) -> ModuleResult:
    """Lovoo (German dating) profile via lovoo.com/user/{h} og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="lovoo_intel: no handle")
    url = f"https://www.lovoo.com/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _og(r.text)
        if not title:
            return ModuleResult()
        display_name = _strip(title, " | LOVOO", " - LOVOO", " | Lovoo", " - Lovoo")
        if not display_name or "lovoo" in display_name.lower()[:5]:
            return ModuleResult()
        return ModuleResult(findings=[_finding("lovoo_intel", "Lovoo", h, url, display_name)])
    except Exception:
        return ModuleResult()
