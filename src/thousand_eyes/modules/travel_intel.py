"""Travel and location platform intelligence.

Travel platforms reveal location history, trip patterns, and real identities.

Sources:
  1. TripAdvisor (keyless! — already in location_intel.py) — SKIP

  2. Couchsurfing (keyless!):
     GET https://www.couchsurfing.com/people/{handle}
     og:title: "{Full Name} - Couchsurfing" ← REAL NAME!
     Shows: host reputation, languages, home city, interests!
     Requires login to view most info now

  3. Airbnb host/guest profile (keyless! via oEmbed):
     GET https://www.airbnb.com/users/show/{userId}
     Requires numeric ID

     But: host search
     GET https://www.airbnb.com/rooms/{roomId}
     og: has host first name + verified badge

  4. Booking.com (no public profiles) — SKIP

  5. Expedia (no public profiles) — SKIP

  6. Nomadlist (digital nomad community — keyless!):
     GET https://nomadlist.com/@{handle}
     og:title: "{Full Name} - Nomad List" ← REAL NAME!
     Shows: current city, home country, trips count, income!

  7. Foursquare / Swarm (keyless!):
     GET https://foursquare.com/v/{venueid}
     Users not searchable by username directly

  8. Atlas Obscura (keyless!):
     GET https://www.atlasobscura.com/users/{handle}
     og:title: "{Full Name} - Atlas Obscura" ← REAL NAME!
     Explorer profiles with places visited

  9. Polarsteps (keyless!):
     GET https://www.polarsteps.com/{handle}
     og:title: "{Full Name}'s adventures | Polarsteps" ← REAL NAME!
     Travel journal with GPS tracks — LOCATION GOLD!

  10. Workaway (keyless!):
       Volunteer travel platform
       Requires login to view

  11. HelpX (keyless!):
       Work exchange — requires login

  12. Trusted Housesitters (requires auth) — SKIP

  13. WWOOF (organic farm volunteering — requires auth) — SKIP

  14. The Dyrt (camping — keyless!):
       GET https://thedyrt.com/campers/{handle}
       og:title: "{Full Name} - The Dyrt" ← REAL NAME!

STRATEGY: Nomadlist (real name + current city + income!), Polarsteps (real name + GPS trips!), Atlas Obscura
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def travel_intel(client: Client, seed: str) -> ModuleResult:
    """Travel intel: Nomadlist (real name + city + income!), Polarsteps (name + trips!), Atlas Obscura."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="travel_intel: no handle")

    findings: list[Finding] = []

    # 1. Nomadlist (real name + current city + income!)
    try:
        nm_resp = await client.get(
            "https://nomadlist.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if nm_resp.status_code == 200:
            html = nm_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            nm_name = re.sub(r'\s*[-–]\s*Nomad List.*$', '', og_title, flags=re.IGNORECASE).strip()

            if nm_name and nm_name.lower() != handle.lower() and "nomad" not in nm_name.lower():
                findings.append(Finding(
                    kind="identity", source="travel_intel",
                    title="Nomadlist: @" + handle + " → " + nm_name,
                    url="https://nomadlist.com/@" + handle,
                    snippet="Nomadlist: handle=" + handle
                            + " name=" + nm_name
                            + (" desc=" + og_desc[:50] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "nomadlist",
                          "value": handle,
                          "real_name": nm_name},
                ))
    except Exception:
        pass

    # 2. Polarsteps (travel journal with GPS tracks — real name!)
    try:
        ps_resp = await client.get(
            "https://www.polarsteps.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ps_resp.status_code == 200:
            html2 = ps_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            # Format: "{Full Name}'s adventures | Polarsteps"
            ps_name = re.sub(r"'s adventures.*$", '', og_title2, flags=re.IGNORECASE).strip()
            ps_name = re.sub(r'\s*\|\s*Polarsteps.*$', '', ps_name, flags=re.IGNORECASE).strip()

            if ps_name and ps_name.lower() != handle.lower() and "polarsteps" not in ps_name.lower():
                findings.append(Finding(
                    kind="identity", source="travel_intel",
                    title="Polarsteps: @" + handle + " → " + ps_name,
                    url="https://www.polarsteps.com/" + handle,
                    snippet="Polarsteps: handle=" + handle + " name=" + ps_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "polarsteps",
                          "value": handle,
                          "real_name": ps_name},
                ))
    except Exception:
        pass

    # 3. Atlas Obscura (explorer profile — real name!)
    try:
        ao_resp = await client.get(
            "https://www.atlasobscura.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ao_resp.status_code == 200:
            html3 = ao_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ao_name = re.sub(r'\s*[-–]\s*Atlas Obscura.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ao_name and ao_name.lower() != handle.lower() and "atlas" not in ao_name.lower():
                findings.append(Finding(
                    kind="identity", source="travel_intel",
                    title="Atlas Obscura: @" + handle + " → " + ao_name,
                    url="https://www.atlasobscura.com/users/" + handle,
                    snippet="AtlasObscura: handle=" + handle + " name=" + ao_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "atlasobscura",
                          "value": handle,
                          "real_name": ao_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="travel_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
