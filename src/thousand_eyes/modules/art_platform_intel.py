"""Art/creative platform intelligence — artist profiles, creative portfolios.

Creative platforms often have public profiles with real names and locations.

Sources:
  1. DeviantArt (keyless!):
     GET https://www.deviantart.com/{handle}
     og:title: "{handle} | DeviantArt"
     API (keyless!):
     GET https://www.deviantart.com/api/v1/oauth2/user/profile?username={handle}&expand=user.details,user.geo&client_id=client_id
     Requires client_id — but basic profile:
     GET https://www.deviantart.com/{handle}/about
     og: has real name and location!

  2. ArtStation (keyless!):
     GET https://www.artstation.com/{handle}
     og:title: "{Full Name} - {Job} | ArtStation"
     og:description: "location, followers"

     API (keyless!):
     GET https://www.artstation.com/users/{handle}/quick.json
     Returns: id, username, full_name, job_title, country, city, followers_count, following_count!

  3. Redbubble (keyless!):
     GET https://www.redbubble.com/people/{handle}/shop
     og:title: "{Full Name} | Redbubble"
     og:description: location sometimes

  4. Society6 (keyless!):
     GET https://society6.com/{handle}
     og:title: "{Full Name}'s Art Prints | Society6"

  5. Behance (keyless!):
     Already in portfolio_intel.py

  6. Dribbble (keyless!):
     Already in portfolio_intel.py

  7. Artfol (keyless!):
     GET https://artfol.co/@{handle}

  8. Newgrounds (keyless!):
     GET https://www.newgrounds.com/portal/view/author/{handle}
     GET https://www.newgrounds.com/api/author/{handle}
     Returns: author info

  9. FurAffinity (keyless!):
     GET https://www.furaffinity.net/user/{handle}
     Niche but large community

  10. Pixiv (keyless basic):
       GET https://www.pixiv.net/en/users/{id}
       Requires numeric ID, not handle

STRATEGY: ArtStation quick.json (name + country + job!), DeviantArt about, Redbubble og:
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def art_platform_intel(client: Client, seed: str) -> ModuleResult:
    """Art platform intel: ArtStation JSON (name + country + job!), DeviantArt, Redbubble."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="art_platform_intel: no handle")

    findings: list[Finding] = []

    # 1. ArtStation quick.json (keyless! — name, country, city, job!)
    try:
        as_data = await client.get_json(
            "https://www.artstation.com/users/" + handle + "/quick.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(as_data, dict) and as_data.get("username"):
            full_name = as_data.get("full_name") or ""
            job_title = as_data.get("job_title") or ""
            country = as_data.get("country") or ""
            city = as_data.get("city") or ""
            followers = as_data.get("followers_count") or 0
            following = as_data.get("following_count") or 0

            if full_name:
                location_parts = [p for p in [city, country] if p]
                location = ", ".join(location_parts)

                findings.append(Finding(
                    kind="identity", source="art_platform_intel",
                    title="ArtStation: " + full_name + (" — " + job_title[:30] if job_title else "")
                          + (" [" + location + "]" if location else ""),
                    url="https://www.artstation.com/" + handle,
                    snippet="ArtStation: name=" + full_name
                            + (" job=" + job_title[:40] if job_title else "")
                            + (" location=" + location if location else "")
                            + (" followers=" + str(followers) if followers else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "artstation",
                          "value": handle,
                          "real_name": full_name,
                          "job_title": job_title,
                          "location": location},
                ))

                if len(full_name.split()) >= 2:
                    findings.append(Finding(
                        kind="identity", source="art_platform_intel",
                        title="ArtStation real name: " + full_name,
                        url="https://www.artstation.com/" + handle,
                        snippet="ArtStation quick.json: full_name=" + full_name,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "value": "real_name=" + full_name},
                        emit_lead={"kind": "name", "value": full_name},
                    ))
    except Exception:
        pass

    # 2. DeviantArt about page
    try:
        da_resp = await client.get(
            "https://www.deviantart.com/" + handle + "/about",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if da_resp.status_code == 200:
            html = da_resp.text
            # DeviantArt has og: tags
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            if og_title and "DeviantArt" in og_title:
                # Format: "{handle} | DeviantArt" or "{handle} - {real name} | DeviantArt"
                profile = og_title.replace("| DeviantArt", "").strip()

                # Look for real name in page JSON
                name_m = re.search(r'"realname":"([^"]+)"', html)
                location_m = re.search(r'"country":"([^"]+)"', html)
                name = name_m.group(1).strip() if name_m else ""
                location = location_m.group(1).strip() if location_m else ""

                if name and name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="art_platform_intel",
                        title="DeviantArt: @" + handle + " → " + name,
                        url="https://www.deviantart.com/" + handle,
                        snippet="DeviantArt: handle=" + handle + " real_name=" + name
                                + (" country=" + location if location else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "deviantart",
                              "value": handle,
                              "real_name": name,
                              "location": location},
                    ))
    except Exception:
        pass

    # 3. Redbubble og: tags
    try:
        rb_resp = await client.get(
            "https://www.redbubble.com/people/" + handle + "/shop",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rb_resp.status_code == 200:
            html3 = rb_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""

            if og_title3 and "Redbubble" in og_title3:
                rb_name = og_title3.replace("'s Art Prints", "").replace("| Redbubble", "").strip()
                if rb_name and rb_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="art_platform_intel",
                        title="Redbubble: " + rb_name,
                        url="https://www.redbubble.com/people/" + handle,
                        snippet="Redbubble og:title=" + rb_name,
                        evidence="page_check", tier=2,
                        data={"class": "identity", "platform": "redbubble",
                              "value": handle},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="art_platform_intel: no art platform data for @" + handle)
    return ModuleResult(findings=findings)
