"""Local business intelligence — directories, review platforms, and service marketplaces.

Checks 15 local business / home-services directories for professional profiles.
Each arm fetches one URL, extracts the og:title, strips the platform suffix,
and emits a tier-2 "account" finding when a real profile is found.

Platforms:
  Yelp user, Google Maps contributor, TripAdvisor reviewer, Angi pro,
  HomeAdvisor pro, Thumbtack professional, Houzz professional, hipages AU,
  Bark.com professional, CheckATrade UK, Rated People UK, Bidvine UK,
  Yellow Pages, Better Business Bureau, Manta.com small business.

Evidence = "profile_page", tier = 2, kind = "account".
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


async def yelp_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Yelp user profile: https://www.yelp.com/user_details?userid={h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="yelp_deep_intel: need handle (no spaces)")
    url = f"https://www.yelp.com/user_details?userid={h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"yelp_deep_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"yelp_deep_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"yelp_deep_intel: no og:title for {h!r}")
    title = _strip(og, " | Yelp", " - Yelp", "'s Profile", " on Yelp").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"yelp_deep_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="yelp_deep_intel",
        title=f"Yelp: {title}", url=url,
        snippet=f"Yelp: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "yelp"},
    )])


async def google_maps_intel(client: Client, seed: str) -> ModuleResult:
    """Google Maps contributor: https://maps.google.com/maps/contrib/{h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="google_maps_intel: need handle (no spaces)")
    url = f"https://maps.google.com/maps/contrib/{h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"google_maps_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"google_maps_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"google_maps_intel: no og:title for {h!r}")
    title = _strip(og, " - Google Maps", " | Google Maps").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"google_maps_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="google_maps_intel",
        title=f"Google Maps: {title}", url=url,
        snippet=f"Google Maps: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "google_maps"},
    )])


async def tripadvisor_deep_intel(client: Client, seed: str) -> ModuleResult:
    """TripAdvisor reviewer: https://www.tripadvisor.com/members/{h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="tripadvisor_deep_intel: need handle (no spaces)")
    url = f"https://www.tripadvisor.com/members/{h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"tripadvisor_deep_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"tripadvisor_deep_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"tripadvisor_deep_intel: no og:title for {h!r}")
    title = _strip(og,
                   " - Tripadvisor", " | Tripadvisor",
                   " - TripAdvisor", " | TripAdvisor").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"tripadvisor_deep_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="tripadvisor_deep_intel",
        title=f"TripAdvisor: {title}", url=url,
        snippet=f"TripAdvisor: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "tripadvisor"},
    )])


async def angi_intel(client: Client, seed: str) -> ModuleResult:
    """Angi (formerly Angie's List) pro: https://www.angi.com/companylist/us/{h}.htm"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="angi_intel: need handle (no spaces)")
    url = f"https://www.angi.com/companylist/us/{h}.htm"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"angi_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"angi_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"angi_intel: no og:title for {h!r}")
    title = _strip(og, " | Angi", " - Angi", " - Angie's List").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"angi_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="angi_intel",
        title=f"Angi: {title}", url=url,
        snippet=f"Angi: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "angi"},
    )])


async def homeadvisor_intel(client: Client, seed: str) -> ModuleResult:
    """HomeAdvisor pro profile: https://www.homeadvisor.com/rated.{h}.html"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="homeadvisor_intel: need handle (no spaces)")
    url = f"https://www.homeadvisor.com/rated.{h}.html"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"homeadvisor_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"homeadvisor_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"homeadvisor_intel: no og:title for {h!r}")
    title = _strip(og, " | HomeAdvisor", " - HomeAdvisor").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"homeadvisor_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="homeadvisor_intel",
        title=f"HomeAdvisor: {title}", url=url,
        snippet=f"HomeAdvisor: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "homeadvisor"},
    )])


async def thumbtack_intel(client: Client, seed: str) -> ModuleResult:
    """Thumbtack professional: https://www.thumbtack.com/profile/{h}/"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="thumbtack_intel: need handle (no spaces)")
    url = f"https://www.thumbtack.com/profile/{h}/"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"thumbtack_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"thumbtack_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"thumbtack_intel: no og:title for {h!r}")
    title = _strip(og, " | Thumbtack", " - Thumbtack").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"thumbtack_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="thumbtack_intel",
        title=f"Thumbtack: {title}", url=url,
        snippet=f"Thumbtack: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "thumbtack"},
    )])


async def houzz_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Houzz professional: https://www.houzz.com/pro/{h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="houzz_deep_intel: need handle (no spaces)")
    url = f"https://www.houzz.com/pro/{h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"houzz_deep_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"houzz_deep_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"houzz_deep_intel: no og:title for {h!r}")
    title = _strip(og, " | Houzz", " - Houzz").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"houzz_deep_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="houzz_deep_intel",
        title=f"Houzz: {title}", url=url,
        snippet=f"Houzz: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "houzz"},
    )])


async def hipages_intel(client: Client, seed: str) -> ModuleResult:
    """hipages Australia trades: https://hipages.com.au/{h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="hipages_intel: need handle (no spaces)")
    url = f"https://hipages.com.au/{h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"hipages_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"hipages_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"hipages_intel: no og:title for {h!r}")
    title = _strip(og, " | hipages", " - hipages").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"hipages_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="hipages_intel",
        title=f"hipages: {title}", url=url,
        snippet=f"hipages: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "hipages"},
    )])


async def bark_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Bark.com professional: https://www.bark.com/en/gb/{h}/"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="bark_deep_intel: need handle (no spaces)")
    url = f"https://www.bark.com/en/gb/{h}/"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"bark_deep_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"bark_deep_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"bark_deep_intel: no og:title for {h!r}")
    title = _strip(og, " | Bark", " - Bark", " - Bark.com", " | Bark.com").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"bark_deep_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="bark_deep_intel",
        title=f"Bark: {title}", url=url,
        snippet=f"Bark: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "bark"},
    )])


async def checkatrade_intel(client: Client, seed: str) -> ModuleResult:
    """CheckATrade UK trades: https://www.checkatrade.com/trades/{h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="checkatrade_intel: need handle (no spaces)")
    url = f"https://www.checkatrade.com/trades/{h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"checkatrade_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"checkatrade_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"checkatrade_intel: no og:title for {h!r}")
    title = _strip(og, " | Checkatrade", " - Checkatrade").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"checkatrade_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="checkatrade_intel",
        title=f"Checkatrade: {title}", url=url,
        snippet=f"Checkatrade: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "checkatrade"},
    )])


async def rated_people_intel(client: Client, seed: str) -> ModuleResult:
    """Rated People UK: https://www.ratedpeople.com/profile/{h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="rated_people_intel: need handle (no spaces)")
    url = f"https://www.ratedpeople.com/profile/{h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"rated_people_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"rated_people_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"rated_people_intel: no og:title for {h!r}")
    title = _strip(og, " | Rated People", " - Rated People").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"rated_people_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="rated_people_intel",
        title=f"Rated People: {title}", url=url,
        snippet=f"Rated People: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "rated_people"},
    )])


async def bidvine_intel(client: Client, seed: str) -> ModuleResult:
    """Bidvine pro service UK: https://bidvine.com/pro/{h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="bidvine_intel: need handle (no spaces)")
    url = f"https://bidvine.com/pro/{h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"bidvine_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"bidvine_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"bidvine_intel: no og:title for {h!r}")
    title = _strip(og, " | Bidvine", " - Bidvine").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"bidvine_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="bidvine_intel",
        title=f"Bidvine: {title}", url=url,
        snippet=f"Bidvine: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "bidvine"},
    )])


async def yellow_pages_intel(client: Client, seed: str) -> ModuleResult:
    """Yellow Pages business: https://www.yellowpages.com/{h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="yellow_pages_intel: need handle (no spaces)")
    url = f"https://www.yellowpages.com/{h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"yellow_pages_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"yellow_pages_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"yellow_pages_intel: no og:title for {h!r}")
    title = _strip(og, " | Yellow Pages", " - Yellow Pages",
                   " | YP.com", " - YP.com").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"yellow_pages_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="yellow_pages_intel",
        title=f"Yellow Pages: {title}", url=url,
        snippet=f"Yellow Pages: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "yellow_pages"},
    )])


async def bbb_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Better Business Bureau: https://www.bbb.org/us/{h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="bbb_deep_intel: need handle (no spaces)")
    url = f"https://www.bbb.org/us/{h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"bbb_deep_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"bbb_deep_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"bbb_deep_intel: no og:title for {h!r}")
    title = _strip(og,
                   " | Better Business Bureau", " - Better Business Bureau",
                   " | BBB", " - BBB").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"bbb_deep_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="bbb_deep_intel",
        title=f"BBB: {title}", url=url,
        snippet=f"BBB: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "bbb"},
    )])


async def manta_intel(client: Client, seed: str) -> ModuleResult:
    """Manta.com small business: https://www.manta.com/c/{h}"""
    h = _h(seed)
    if not h or " " in h:
        return ModuleResult(skipped="manta_intel: need handle (no spaces)")
    url = f"https://www.manta.com/c/{h}"
    try:
        resp = await client.get(url, headers=_UA)
    except Exception as exc:
        return ModuleResult(error=f"manta_intel: {exc}")
    if resp.status_code != 200:
        return ModuleResult(error=f"manta_intel: HTTP {resp.status_code}")
    og = _og(resp.text)
    if not og:
        return ModuleResult(error=f"manta_intel: no og:title for {h!r}")
    title = _strip(og, " | Manta", " - Manta", " | Manta.com", " - Manta.com").strip(" ,-|")
    if not title:
        return ModuleResult(error=f"manta_intel: uninformative og:title: {og!r}")
    return ModuleResult(findings=[Finding(
        kind="account", source="manta_intel",
        title=f"Manta: {title}", url=url,
        snippet=f"Manta: og_title={og[:80]}",
        evidence="profile_page", tier=2,
        data={"class": "account", "platform": "manta"},
    )])
