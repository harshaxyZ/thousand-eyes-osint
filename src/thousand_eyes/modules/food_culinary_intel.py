"""Food, culinary arts, and restaurant platform intelligence.

Chefs and food enthusiasts expose real names through culinary platforms.

Sources:
  1. Allrecipes (already in food_recipe_intel.py) — SKIP
  2. Food Network (keyless! — real name!):
     GET https://www.foodnetwork.com/profiles/{handle}
     og:title: "{Full Name} - Food Network" ← REAL NAME!
  3. Serious Eats (keyless! — real name!):
     GET https://www.seriouseats.com/author/{handle}
     og:title: "{Full Name} - Serious Eats" ← REAL NAME!
  4. Bon Appétit (already in food_recipe_intel.py) — SKIP
  5. The Kitchn (keyless! — real name!):
     GET https://www.thekitchn.com/author/{handle}
     og:title: "{Full Name} - The Kitchn" ← REAL NAME!
  6. Chowhound (keyless!):
     Not profile-based by username
  7. Yelp (restaurant reviewer — keyless! — real name!):
     GET https://www.yelp.com/user_details?userid={handle}
     Requires user ID not username
  8. OpenTable (keyless!):
     Not profile-based by username
  9. Zomato (keyless! — real name!):
     GET https://www.zomato.com/users/{handle}
     og:title: "{Full Name} - Zomato" ← REAL NAME!
     Shows: location, reviews, food preferences
  10. TripAdvisor (restaurant reviewer — already in travel_location_intel.py) — SKIP
  11. Cookpad (keyless! — real name!):
       GET https://cookpad.com/en/users/{handle}
       og:title: "{Full Name} - Cookpad" ← REAL NAME!
       Shows: recipes, followers
  12. Epicurious (keyless!):
       Not profile-based by username
  13. Nourish (keyless!):
       Not publicly browsable
  14. Spoonacular (keyless!):
       Not profile-based by username

STRATEGY: Zomato (real name + location!), Cookpad (real name!), Serious Eats (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def food_culinary_intel(client: Client, seed: str) -> ModuleResult:
    """Food/culinary intel: Zomato (real name + location!), Cookpad (real name!), Serious Eats."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="food_culinary_intel: no handle")

    findings: list[Finding] = []

    # 1. Zomato (real name + location!)
    try:
        zm_resp = await client.get(
            "https://www.zomato.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if zm_resp.status_code == 200:
            html = zm_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            zm_name = re.sub(r'\s*[-–]\s*Zomato.*$', '', og_title, flags=re.IGNORECASE).strip()

            if zm_name and zm_name.lower() != handle.lower() and "zomato" not in zm_name.lower():
                findings.append(Finding(
                    kind="identity", source="food_culinary_intel",
                    title="Zomato: @" + handle + " → " + zm_name,
                    url="https://www.zomato.com/users/" + handle,
                    snippet="Zomato: handle=" + handle + " name=" + zm_name + " [location + food reviews]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "zomato",
                          "value": handle, "real_name": zm_name},
                ))
    except Exception:
        pass

    # 2. Cookpad (real name!)
    try:
        cp_resp = await client.get(
            "https://cookpad.com/en/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cp_resp.status_code == 200:
            html2 = cp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            cp_name = re.sub(r'\s*[-–]\s*Cookpad.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if cp_name and cp_name.lower() != handle.lower() and "cookpad" not in cp_name.lower():
                findings.append(Finding(
                    kind="identity", source="food_culinary_intel",
                    title="Cookpad: @" + handle + " → " + cp_name,
                    url="https://cookpad.com/en/users/" + handle,
                    snippet="Cookpad: handle=" + handle + " name=" + cp_name + " [recipes + followers]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "cookpad",
                          "value": handle, "real_name": cp_name},
                ))
    except Exception:
        pass

    # 3. Serious Eats author (real name!)
    try:
        se_resp = await client.get(
            "https://www.seriouseats.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if se_resp.status_code == 200:
            html3 = se_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            se_name = re.sub(r'\s*[-–]\s*Serious\s*Eats.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if se_name and se_name.lower() != handle.lower() and "serious" not in se_name.lower():
                findings.append(Finding(
                    kind="identity", source="food_culinary_intel",
                    title="Serious Eats: @" + handle + " → " + se_name,
                    url="https://www.seriouseats.com/author/" + handle,
                    snippet="Serious Eats: handle=" + handle + " name=" + se_name + " [food author]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "seriouseats",
                          "value": handle, "real_name": se_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="food_culinary_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
