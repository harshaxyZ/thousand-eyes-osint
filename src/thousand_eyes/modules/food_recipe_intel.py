"""Food, recipe, and culinary platform intelligence.

Food bloggers and home cooks expose real identity through recipe sharing platforms.

Sources:
  1. Allrecipes (keyless!):
     GET https://www.allrecipes.com/cook/{handle}/
     og:title: "{Full Name} - Allrecipes" ← REAL NAME!
     Shows: recipe count, reviews

  2. Food Network (keyless!):
     GET https://www.foodnetwork.com/profiles/{handle}
     og:title: "{Full Name} | Food Network" ← REAL NAME!

  3. Epicurious (keyless!):
     GET https://www.epicurious.com/contributors/{handle}
     og:title: "{Full Name} - Epicurious" ← REAL NAME!

  4. Serious Eats (keyless!):
     GET https://www.seriouseats.com/{handle}
     og:title: "{Full Name} - Serious Eats" ← REAL NAME!

  5. Yummly (keyless!):
     GET https://www.yummly.com/user/{handle}
     og:title: "{handle} Recipes on Yummly" (not real name)

  6. Food52 (keyless!):
     GET https://food52.com/{handle}
     og:title: "{handle} Recipes - Food52" (not real name)

  7. Tasty (keyless!):
     GET https://tasty.co/author/{handle}
     og:title: "{Full Name} - Tasty" ← REAL NAME!

  8. TikTok (food content — already in social platforms) — SKIP

  9. Cookpad (keyless!):
     GET https://cookpad.com/en/users/{id}
     Requires numeric ID

  10. BigOven (keyless!):
       GET https://www.bigoven.com/user/{handle}/
       og:title: "{handle}'s Profile - BigOven" (not real name)

  11. Zomato (food delivery — keyless!):
       GET https://www.zomato.com/users/{handle}
       og:title: "{handle} at Zomato" (not real name)
       But: location data!

  12. OpenTable (keyless!):
       GET https://www.opentable.com/profile/{handle}
       Requires login

  13. Yelp (keyless! — already in multiple arms) — SKIP

  14. TripAdvisor (keyless! — already in travel_intel.py) — SKIP

  15. BBC Good Food (keyless!):
       GET https://www.bbcgoodfood.com/user/{handle}/
       og:title: "{Full Name} - BBC Good Food" ← REAL NAME!

  16. Bon Appétit (keyless!):
       GET https://www.bonappetit.com/contributor/{handle}
       og:title: "{Full Name} | Bon Appétit" ← REAL NAME!

  17. Jamie Oliver (keyless!):
       GET https://www.jamieoliver.com/the-community/{handle}/

  18. Tastemade (keyless!):
       GET https://www.tastemade.com/{handle}
       og:title: "{Full Name} - Tastemade" ← REAL NAME!

STRATEGY: Allrecipes (real name!), Tasty (real name!), BBC Good Food (real name!),
          Bon Appétit contributor (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def food_recipe_intel(client: Client, seed: str) -> ModuleResult:
    """Food intel: Allrecipes (real name!), Tasty (real name!), BBC Good Food, Bon Appétit."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="food_recipe_intel: no handle")

    findings: list[Finding] = []

    # 1. Allrecipes (real name!)
    try:
        ar_resp = await client.get(
            "https://www.allrecipes.com/cook/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ar_resp.status_code == 200:
            html = ar_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ar_name = re.sub(r'\s*[-–]\s*Allrecipes.*$', '', og_title, flags=re.IGNORECASE).strip()

            if ar_name and ar_name.lower() != handle.lower() and "allrecipes" not in ar_name.lower():
                findings.append(Finding(
                    kind="identity", source="food_recipe_intel",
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

    # 2. Tasty (BuzzFeed food — real name!)
    try:
        ta_resp = await client.get(
            "https://tasty.co/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ta_resp.status_code == 200:
            html2 = ta_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ta_name = re.sub(r'\s*[-–]\s*Tasty.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ta_name and ta_name.lower() != handle.lower() and "tasty" not in ta_name.lower():
                findings.append(Finding(
                    kind="identity", source="food_recipe_intel",
                    title="Tasty: @" + handle + " → " + ta_name,
                    url="https://tasty.co/author/" + handle,
                    snippet="Tasty: handle=" + handle + " name=" + ta_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "tasty",
                          "value": handle,
                          "real_name": ta_name},
                ))
    except Exception:
        pass

    # 3. Bon Appétit contributor (real name!)
    try:
        ba_resp = await client.get(
            "https://www.bonappetit.com/contributor/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ba_resp.status_code == 200:
            html3 = ba_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ba_name = re.sub(r'\s*\|\s*Bon.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ba_name and ba_name.lower() != handle.lower() and "appétit" not in ba_name.lower() and "bon" not in ba_name.lower():
                findings.append(Finding(
                    kind="identity", source="food_recipe_intel",
                    title="Bon Appétit: @" + handle + " → " + ba_name,
                    url="https://www.bonappetit.com/contributor/" + handle,
                    snippet="Bon Appétit: handle=" + handle + " name=" + ba_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "bon_appetit",
                          "value": handle,
                          "real_name": ba_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="food_recipe_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
