"""Local community and places platform arm — Yelp, Foursquare, Zomato,
TripAdvisor, Airbnb.

Local review and travel platforms often link handles to real identities through
reviewer profiles with real names, locations and profile photos.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.I)
    return m.group(1).strip() if m else ""


async def yelp_user(client: Client, seed: str) -> ModuleResult:
    """Yelp: local business reviews — user profile page via userid parameter."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="yelp_user: no handle")

    # Yelp user pages use userid in URL, but many also have slug-based URLs
    url = f"https://www.yelp.com/user_details?userid={handle}"
    try:
        r = await client.get(url)
        if r.status_code == 200 and handle.lower() in r.text.lower():
            title = _og(r.text)
            for suf in [" | Yelp", " - Yelp"]:
                if suf.lower() in title.lower():
                    title = title[:title.lower().rfind(suf.lower())].strip()
            if title and title.lower() not in ("yelp", ""):
                return ModuleResult(findings=[Finding(
                    kind="account", source="yelp_user",
                    title=f"Yelp: {handle}",
                    url=url,
                    snippet=f"Yelp local review profile: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "yelp_user",
                          "value": handle, "url": url, "display_name": title},
                )])
        return ModuleResult()
    except Exception:
        return ModuleResult()


async def foursquare_user(client: Client, seed: str) -> ModuleResult:
    """Foursquare: location check-in app — og:title exposes user name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="foursquare_user: no handle")

    url = f"https://foursquare.com/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Foursquare", " - Foursquare", " on Foursquare"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("foursquare", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="foursquare_user",
            title=f"Foursquare: {handle}",
            url=url,
            snippet=f"Foursquare location profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "foursquare_user",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def zomato_user(client: Client, seed: str) -> ModuleResult:
    """Zomato: food delivery and restaurant reviews — og:title exposes user name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="zomato_user: no handle")

    url = f"https://www.zomato.com/users/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Zomato", " - Zomato", " on Zomato"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("zomato", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zomato_user",
            title=f"Zomato: {handle}",
            url=url,
            snippet=f"Zomato food review profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zomato_user",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def tripadvisor_member(client: Client, seed: str) -> ModuleResult:
    """TripAdvisor: travel reviews — member profile page check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tripadvisor_member: no handle")

    url = f"https://www.tripadvisor.com/members-{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Tripadvisor", " - Tripadvisor", "- Tripadvisor"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("tripadvisor", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="tripadvisor_member",
            title=f"TripAdvisor: {handle}",
            url=url,
            snippet=f"TripAdvisor travel reviewer profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tripadvisor_member",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def airbnb_user(client: Client, seed: str) -> ModuleResult:
    """Airbnb: home sharing — public host/guest profile page check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="airbnb_user: no handle")

    url = f"https://www.airbnb.com/users/show/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - Airbnb", " | Airbnb"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("airbnb", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="airbnb_user",
            title=f"Airbnb: {handle}",
            url=url,
            snippet=f"Airbnb host/guest profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "airbnb_user",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
