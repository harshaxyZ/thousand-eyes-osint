"""Food and cooking platform intelligence — recipe sites, restaurant reviews.

Foodies often use real names on food platforms. Restaurant reviews → location.

Sources:
  1. Allrecipes (keyless!):
     GET https://www.allrecipes.com/cook/{handle}/
     og:title: "{Full Name}'s Profile" ← REAL NAME!

  2. Food Network Chef (requires TV celebrity) — SKIP for handle

  3. Yelp Elite reviewer (keyless!):
     GET https://www.yelp.com/user_details?userid={id}
     Yelp uses numeric IDs, not handles

     GET https://www.yelp.com/search?find_desc=&find_loc=&user={handle}
     Not feasible without login

  4. Zomato (keyless!):
     GET https://www.zomato.com/users/{handle}
     og:title has user name

  5. TripAdvisor reviewer (keyless! — already in location_intel.py):
     Already covered via AllTrails/TripAdvisor

  6. Cookpad (keyless!):
     GET https://cookpad.com/en/users/{handle}
     og:title: "{Full Name} - Cookpad" ← REAL NAME!
     (Global recipe sharing platform, 100M+ users!)

  7. Tasty (Buzzfeed) — SKIP

  8. Influencer food profiles:
     Not easily scraped without login

  9. OpenTable (requires account) — SKIP

  10. DoorDash / GrubHub (requires account) — SKIP

STRATEGY: Allrecipes profile (real name!), Cookpad profile (real name!), Zomato
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def food_intel(client: Client, seed: str) -> ModuleResult:
    """Food intel: Allrecipes profile (REAL NAME!), Cookpad (real name!), Zomato."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="food_intel: no handle")

    findings: list[Finding] = []

    # 1. Allrecipes cook profile (real name!)
    try:
        ar_resp = await client.get(
            "https://www.allrecipes.com/cook/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ar_resp.status_code == 200:
            html = ar_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            # "Full Name's Profile | Allrecipes"
            ar_name = re.sub(r"'s\s+Profile.*$", '', og_title).strip()
            ar_name = re.sub(r'\s*\|.*$', '', ar_name).strip()

            if ar_name and ar_name.lower() != handle.lower() and "allrecipes" not in ar_name.lower():
                findings.append(Finding(
                    kind="identity", source="food_intel",
                    title="Allrecipes: @" + handle + " → " + ar_name,
                    url="https://www.allrecipes.com/cook/" + handle + "/",
                    snippet="Allrecipes: handle=" + handle + " name=" + ar_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "allrecipes",
                          "value": handle,
                          "real_name": ar_name},
                ))
    except Exception:
        pass

    # 2. Cookpad (keyless! — real name!)
    try:
        cp_resp = await client.get(
            "https://cookpad.com/en/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cp_resp.status_code == 200:
            html2 = cp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            cp_name = re.sub(r'\s*[-–]\s*Cookpad.*$', '', og_title2).strip()

            if cp_name and cp_name.lower() != handle.lower() and "cookpad" not in cp_name.lower():
                findings.append(Finding(
                    kind="identity", source="food_intel",
                    title="Cookpad: @" + handle + " → " + cp_name,
                    url="https://cookpad.com/en/users/" + handle,
                    snippet="Cookpad: handle=" + handle + " name=" + cp_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "cookpad",
                          "value": handle,
                          "real_name": cp_name},
                ))
    except Exception:
        pass

    # 3. Zomato user profile
    try:
        zm_resp = await client.get(
            "https://www.zomato.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if zm_resp.status_code == 200:
            html3 = zm_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            zm_name = re.sub(r'\s*[-–]\s*(Zomato|Reviews).*$', '', og_title3, flags=re.IGNORECASE).strip()

            if zm_name and zm_name.lower() != handle.lower() and "zomato" not in zm_name.lower():
                findings.append(Finding(
                    kind="identity", source="food_intel",
                    title="Zomato: @" + handle + " → " + zm_name,
                    url="https://www.zomato.com/users/" + handle,
                    snippet="Zomato: handle=" + handle + " name=" + zm_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "zomato",
                          "value": handle,
                          "real_name": zm_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="food_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
