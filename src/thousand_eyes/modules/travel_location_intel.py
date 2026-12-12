"""Travel, location, and hospitality platform arms.

Passive public profile detection for travel platforms.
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


async def tripadvisor_profile_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TripAdvisor member profile."""
        h = _h(seed)
        url = f"https://www.tripadvisor.com/members/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Tripadvisor", " - Tripadvisor")
        if not og:
            return ModuleResult()
        # Extract review count
        review_m = re.search(r'(\d+)\s+(?:reviews?|contributions?)', r.text, re.I)
        snippet = f"TripAdvisor member: {og}"
        if review_m:
            snippet += f" — {review_m.group(1)} reviews"
        return ModuleResult(findings=[Finding(
            kind="account", source="tripadvisor_profile_intel",
            title=f"TripAdvisor: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tripadvisor", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def airbnb_host_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Airbnb host profile public page."""
        h = _h(seed)
        url = f"https://www.airbnb.com/users/show/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Airbnb", " | Airbnb")
        if not og:
            return ModuleResult()
        review_m = re.search(r'(\d+)\s+reviews?', r.text, re.I)
        snippet = f"Airbnb host: {og}"
        if review_m:
            snippet += f" — {review_m.group(1)} reviews"
        return ModuleResult(findings=[Finding(
            kind="account", source="airbnb_host_intel",
            title=f"Airbnb host: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "airbnb", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def booking_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Booking.com property host profile."""
        h = _h(seed)
        url = f"https://www.booking.com/hotel/us/{h}.html"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " - Booking.com", " | Booking.com")
        if not og:
            return ModuleResult()
        snippet = f"Booking.com: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="booking_intel",
            title=f"Booking.com: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "booking", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def vrbo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """VRBO vacation rental host."""
        h = _h(seed)
        url = f"https://www.vrbo.com/owner/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Vrbo", " - Vrbo")
        if not og:
            return ModuleResult()
        snippet = f"VRBO host: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="vrbo_intel",
            title=f"VRBO: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vrbo", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def couchsurfing_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """CouchSurfing traveler profile."""
        h = _h(seed)
        url = f"https://www.couchsurfing.com/people/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Couchsurfing", " - Couchsurfing")
        if not og:
            return ModuleResult()
        snippet = f"CouchSurfing: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="couchsurfing_intel",
            title=f"CouchSurfing: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "couchsurfing", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def nomadlist_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Nomad List digital nomad profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://nomadlist.com/@{h}.json",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        name = d.get("name") or h
        username = d.get("username") or h
        country = d.get("location", {}).get("country") or "" if isinstance(d.get("location"), dict) else ""
        city = d.get("location", {}).get("city") or "" if isinstance(d.get("location"), dict) else ""
        trips = d.get("trips_count") or 0
        url = f"https://nomadlist.com/@{h}"
        snippet = f"Nomad List: {name} (@{username})"
        if city and country:
            snippet += f" — in {city}, {country}"
        elif country:
            snippet += f" — in {country}"
        if trips:
            snippet += f" / {trips} trips"
        return ModuleResult(findings=[Finding(
            kind="account", source="nomadlist_intel",
            title=f"Nomad List: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "nomadlist", "value": h,
                  "url": url, "display_name": name, "country": country, "trips": trips},
        )])
    except Exception:
        return ModuleResult()

async def tripit_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TripIt travel itinerary profile."""
        h = _h(seed)
        url = f"https://www.tripit.com/people/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | TripIt", " - TripIt")
        if not og:
            return ModuleResult()
        snippet = f"TripIt: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="tripit_intel",
            title=f"TripIt: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tripit", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def travello_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Travello travel community profile."""
        h = _h(seed)
        url = f"https://travelloapp.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Travello")
        if not og:
            return ModuleResult()
        snippet = f"Travello: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="travello_intel",
            title=f"Travello: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "travello", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def polarsteps_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Polarsteps travel tracking profile."""
        h = _h(seed)
        url = f"https://www.polarsteps.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Polarsteps", " - Polarsteps")
        if not og:
            return ModuleResult()
        snippet = f"Polarsteps: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="polarsteps_intel",
            title=f"Polarsteps: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "polarsteps", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def komoot_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Komoot hiking/cycling route planner profile."""
        h = _h(seed)
        url = f"https://www.komoot.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | komoot", " - komoot")
        if not og:
            return ModuleResult()
        # Extract tour count
        tours_m = re.search(r'(\d+)\s+(?:tours?|routes?|hikes?)', r.text, re.I)
        snippet = f"Komoot: {og}"
        if tours_m:
            snippet += f" — {tours_m.group(1)} tours"
        return ModuleResult(findings=[Finding(
            kind="account", source="komoot_intel",
            title=f"Komoot: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "komoot", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def alltrails_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AllTrails hiking profile."""
        h = _h(seed)
        url = f"https://www.alltrails.com/members/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | AllTrails", " - AllTrails")
        if not og:
            return ModuleResult()
        snippet = f"AllTrails: {og}"
        return ModuleResult(findings=[Finding(
            kind="account", source="alltrails_intel",
            title=f"AllTrails: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "alltrails", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

async def mapillary_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Mapillary street-level photo contributor (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://graph.mapillary.com/users?usernames={h}&fields=id,username,bio,is_organization",
            headers={"Authorization": "OAuth ", "Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = d.get("data") or []
        if not data:
            return ModuleResult()
        user = data[0]
        username = user.get("username") or h
        bio = user.get("bio") or ""
        url = f"https://www.mapillary.com/app/user/{username}"
        snippet = f"Mapillary: {username}"
        if bio:
            snippet += f" — {bio[:60]}"
        return ModuleResult(findings=[Finding(
            kind="account", source="mapillary_intel",
            title=f"Mapillary: {username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mapillary", "value": h,
                  "url": url, "display_name": username},
        )])
    except Exception:
        return ModuleResult()

async def openstreetmap_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """OpenStreetMap contributor profile (JSON API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.openstreetmap.org/api/0.6/user/details.json",
            headers={"Accept": "application/json"}
        )
        # Try public user search
        r2 = await client.get(
            f"https://www.openstreetmap.org/user/{h}.json",
            headers={"Accept": "application/json"}
        )
        if r2.status_code != 200:
            return ModuleResult()
        d = r2.json() or {}
        user = d.get("user") or {}
        display_name = user.get("display_name") or h
        changesets = user.get("changesets", {}).get("count") or 0 if isinstance(user.get("changesets"), dict) else 0
        description = user.get("description") or ""
        url = f"https://www.openstreetmap.org/user/{h}"
        snippet = f"OpenStreetMap: {display_name}"
        if changesets:
            snippet += f" — {changesets} changesets"
        return ModuleResult(findings=[Finding(
            kind="account", source="openstreetmap_intel",
            title=f"OpenStreetMap: {display_name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "openstreetmap", "value": h,
                  "url": url, "display_name": display_name, "changesets": changesets},
        )])
    except Exception:
        return ModuleResult()

async def geocaching_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Geocaching.com profile public page."""
        h = _h(seed)
        url = f"https://www.geocaching.com/p/default.aspx?guid={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | Geocaching", " - Geocaching")
        if not og:
            return ModuleResult()
        finds_m = re.search(r'(\d+)\s+(?:caches?\s+found|finds?)', r.text, re.I)
        snippet = f"Geocaching: {og}"
        if finds_m:
            snippet += f" — {finds_m.group(1)} finds"
        return ModuleResult(findings=[Finding(
            kind="account", source="geocaching_intel",
            title=f"Geocaching: {og}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "geocaching", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()

