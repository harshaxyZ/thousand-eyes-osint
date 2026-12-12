"""Hobby and interest platform intelligence.

People's hobbies reveal their real identity through niche communities.

Sources:
  COOKING/FOOD:
  1. AllRecipes (keyless!):
     Not useful for handle → identity

  2. FoodNetwork community:
     Not publicly crawlable

  DESIGN:
  3. Dribbble (design — keyless!):
     GET https://dribbble.com/{handle}
     og:title: "{Full Name} - Dribbble" ← REAL NAME!
     og:description: "{job_title} from {city}"

  4. Behance (design — keyless!):
     GET https://www.behance.net/{handle}
     og:title: "{Full Name} - Behance" ← REAL NAME!
     GET https://www.behance.net/v2/users/{handle}?client_id=...
     API needs client_id — but og: works!

  FINANCE:
  5. Seeking Alpha (stock market blog — keyless!):
     GET https://seekingalpha.com/user/{id}
     Needs numeric ID — hard
     GET https://seekingalpha.com/author/{handle}
     og:title: "{Full Name} - Seeking Alpha" ← REAL NAME + bio!

  6. StockTwits (keyless!):
     GET https://api.stocktwits.com/api/2/users/show.json?username={handle}
     Returns: id, username, name (real name!), avatar_url, description (bio!), location!, website_url!
     Following/followers counts, trading experience!

  PHOTOGRAPHY:
  7. 500px (keyless! — already in travel_intel.py)

  8. Flickr (keyless!):
     GET https://www.flickr.com/services/rest/?method=flickr.people.findByUsername&username={handle}&format=json&nojsoncallback=1&api_key=your_key
     Keyless alternative: og: tags
     GET https://www.flickr.com/people/{handle}/
     og:title: "{handle}'s Photostream | Flickr"

  SPORTS:
  9. Chess.com (keyless! — already in faceit_intel.py as bonus)

  10. FigmaDesign (keyless!):
       GET https://www.figma.com/@{handle}
       og:title: "{Full Name}'s Figma Profile" ← REAL NAME!

STRATEGY: Dribbble (real name + city!), Behance (real name!), StockTwits (name + location!), Figma (name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def hobby_intel(client: Client, seed: str) -> ModuleResult:
    """Hobby intel: Dribbble (real name + city!), Behance (name!), StockTwits (name + location!), Figma."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="hobby_intel: no handle")

    findings: list[Finding] = []

    # 1. Dribbble (design — og:title has REAL NAME + city!)
    try:
        drib_resp = await client.get(
            "https://dribbble.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if drib_resp.status_code == 200:
            html = drib_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "Dribbble" in og_title:
                # Format: "{Full Name} - Dribbble"
                drib_name = og_title.replace("- Dribbble", "").strip()
                # og:desc: "Designer from {City}, {Country}" or "{Job Title}"
                location_m = re.search(r'from ([^,]+(?:, [^,]+)?)', og_desc, re.IGNORECASE)
                location = location_m.group(1).strip() if location_m else ""

                if drib_name and drib_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="hobby_intel",
                        title="Dribbble: " + drib_name + " (@" + handle + ")"
                              + (" [" + location + "]" if location else ""),
                        url="https://dribbble.com/" + handle,
                        snippet="Dribbble: name=" + drib_name
                                + (" location=" + location if location else "")
                                + (" desc=" + og_desc[:30] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "dribbble",
                              "value": handle,
                              "real_name": drib_name,
                              "location": location},
                    ))
    except Exception:
        pass

    # 2. Behance (design — og:title has REAL NAME!)
    try:
        beh_resp = await client.get(
            "https://www.behance.net/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if beh_resp.status_code == 200:
            html2 = beh_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""
            og_desc2 = desc_m2.group(1).strip() if desc_m2 else ""

            if og_title2 and "Behance" in og_title2:
                beh_name = og_title2.replace("- Behance", "").strip()
                if beh_name and beh_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="hobby_intel",
                        title="Behance: " + beh_name + " (@" + handle + ")",
                        url="https://www.behance.net/" + handle,
                        snippet="Behance: name=" + beh_name
                                + (" desc=" + og_desc2[:40] if og_desc2 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "behance",
                              "value": handle,
                              "real_name": beh_name},
                    ))
    except Exception:
        pass

    # 3. StockTwits (trading community — keyless API! name + location!)
    try:
        st_data = await client.get_json(
            "https://api.stocktwits.com/api/2/users/show.json?username=" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(st_data, dict) and st_data.get("user"):
            user = st_data.get("user") or {}
            st_name = user.get("name") or ""
            st_username = user.get("username") or handle
            st_desc = user.get("description") or ""
            st_location = user.get("location") or ""
            st_website = user.get("website_url") or ""
            st_followers = user.get("followers") or 0
            st_following = user.get("following") or 0

            if st_name or st_location:
                findings.append(Finding(
                    kind="identity" if st_name else "account",
                    source="hobby_intel",
                    title="StockTwits: " + (st_name or st_username)
                          + (" [" + st_location + "]" if st_location else ""),
                    url="https://stocktwits.com/" + st_username,
                    snippet="StockTwits: name=" + (st_name or "?")
                            + (" location=" + st_location if st_location else "")
                            + (" bio=" + st_desc[:30] if st_desc else "")
                            + (" website=" + st_website[:30] if st_website else "")
                            + (" followers=" + str(st_followers) if st_followers else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity" if st_name else "account",
                          "platform": "stocktwits",
                          "value": st_username,
                          "real_name": st_name,
                          "location": st_location},
                ))
    except Exception:
        pass

    # 4. Figma (design — og:title has REAL NAME!)
    try:
        fig_resp = await client.get(
            "https://www.figma.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fig_resp.status_code == 200:
            html3 = fig_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""

            if og_title3 and "Figma" in og_title3:
                # Format: "{Full Name}'s Figma Profile" or "{Full Name} | Figma"
                fig_name = og_title3.replace("'s Figma Profile", "").replace("| Figma", "").strip()
                if fig_name and fig_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="hobby_intel",
                        title="Figma: " + fig_name + " (@" + handle + ")",
                        url="https://www.figma.com/@" + handle,
                        snippet="Figma: name=" + fig_name,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "figma",
                              "value": handle,
                              "real_name": fig_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="hobby_intel: no hobby/design data for @" + handle)
    return ModuleResult(findings=findings)
