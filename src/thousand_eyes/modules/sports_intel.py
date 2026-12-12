"""Sports and fitness platform intelligence — Strava, Nike Run, Garmin, Chess.com.

Athletes often use real names on sports platforms for competition tracking.

Sources:
  1. Strava (keyless!):
     GET https://www.strava.com/athletes/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     (Strava profiles often public, real name required for competition)

     NOTE: Strava moved to numeric IDs for athletes
     But search endpoint: GET https://www.strava.com/api/v3/athletes/search?q={handle}
     Requires API token (too hard)

     GET https://www.strava.com/athletes/{handle} → mostly redirects
     Try: GET https://www.strava.com/u/{handle} (club page)

  2. Chess.com (keyless! — ALREADY HAVE chess_com arm):
     Already have chess_com arm but limited

     Full Chess.com API (keyless!):
     GET https://api.chess.com/pub/player/{handle}
     Returns: { name, username, followers, country, status, joined, last_online }
     Real name + country!

  3. Lichess (keyless! — ALREADY HAVE lichess arm):
     Already covered

  4. Garmin Connect (requires login) — SKIP

  5. Nike Run (requires login) — SKIP

  6. MapMyFitness / Under Armour (requires login) — SKIP

  7. Komoot (keyless!):
     GET https://www.komoot.com/user/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     Hiking/cycling app with real identity

  8. AllTrails (keyless! — already in location_intel.py):
     Already covered

  9. Zwift (keyless! via ZwiftPower):
     GET https://zwiftpower.com/profile.php?z={id}
     Not easily searchable by handle

  10. Peloton (keyless!):
       GET https://api.onepeloton.com/api/user/{handle}
       Returns: { username, name, location, following, followers }
       Real name + location!

STRATEGY: Chess.com API (name + country! keyless!), Peloton API (name + location!), Komoot (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def sports_intel(client: Client, seed: str) -> ModuleResult:
    """Sports intel: Chess.com API (name + country!), Peloton API (name + location!), Komoot."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="sports_intel: no handle")

    findings: list[Finding] = []

    # 1. Chess.com API (keyless! — real name + country!)
    try:
        chess_data = await client.get_json(
            "https://api.chess.com/pub/player/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(chess_data, dict) and chess_data.get("@id"):
            chess_name = chess_data.get("name") or ""
            chess_country = chess_data.get("country") or ""
            chess_followers = chess_data.get("followers") or 0
            chess_joined = chess_data.get("joined") or 0
            chess_status = chess_data.get("status") or ""

            # Country is a URL like "https://api.chess.com/pub/country/US"
            country_code = chess_country.split("/")[-1] if chess_country else ""

            if chess_name:
                findings.append(Finding(
                    kind="identity", source="sports_intel",
                    title="Chess.com: @" + handle + " → " + chess_name
                          + (" (" + country_code + ")" if country_code else "")
                          + (" " + str(chess_followers) + " followers" if chess_followers else ""),
                    url="https://www.chess.com/member/" + handle,
                    snippet="Chess.com: handle=" + handle
                            + " name=" + chess_name
                            + (" country=" + country_code if country_code else "")
                            + (" followers=" + str(chess_followers) if chess_followers else "")
                            + (" status=" + chess_status if chess_status else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "chess.com",
                          "value": handle,
                          "real_name": chess_name,
                          "country": country_code},
                ))
    except Exception:
        pass

    # 2. Peloton API (keyless! — name + location!)
    try:
        pelo_data = await client.get_json(
            "https://api.onepeloton.com/api/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(pelo_data, dict) and pelo_data.get("username"):
            pelo_name = pelo_data.get("name") or ""
            pelo_location = pelo_data.get("location") or ""
            pelo_followers = pelo_data.get("total_followers") or 0

            if pelo_name:
                findings.append(Finding(
                    kind="identity", source="sports_intel",
                    title="Peloton: @" + handle + " → " + pelo_name
                          + (" (" + pelo_location + ")" if pelo_location else ""),
                    url="https://www.onepeloton.com/members/" + handle + "/overview",
                    snippet="Peloton: handle=" + handle
                            + " name=" + pelo_name
                            + (" location=" + pelo_location if pelo_location else "")
                            + (" followers=" + str(pelo_followers) if pelo_followers else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "peloton",
                          "value": handle,
                          "real_name": pelo_name,
                          "location": pelo_location},
                ))
    except Exception:
        pass

    # 3. Komoot (real name in og:title!)
    try:
        ko_resp = await client.get(
            "https://www.komoot.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ko_resp.status_code == 200:
            html = ko_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ko_name = re.sub(r'\s*[-–]\s*Komoot.*$', '', og_title).strip()

            if ko_name and ko_name.lower() != handle.lower() and "komoot" not in ko_name.lower():
                findings.append(Finding(
                    kind="identity", source="sports_intel",
                    title="Komoot: @" + handle + " → " + ko_name,
                    url="https://www.komoot.com/user/" + handle,
                    snippet="Komoot: handle=" + handle + " name=" + ko_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "komoot",
                          "value": handle,
                          "real_name": ko_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="sports_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
