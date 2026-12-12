"""Art and design community intelligence — DeviantArt, ArtStation, Pixiv, etc.

Artists often build strong identity on these platforms with real names.

Sources:
  1. DeviantArt (keyless!):
     GET https://www.deviantart.com/{handle}
     og:title: "{Full Name} on DeviantArt" ← REAL NAME!
     Shows: gallery, watchers, deviations count

  2. ArtStation (keyless!):
     GET https://www.artstation.com/{handle}
     og:title: "{Full Name} - ArtStation" ← REAL NAME!
     og:description: has location, job title!
     Heavily used by game/film industry artists

     ArtStation API (keyless!):
     GET https://www.artstation.com/users/{handle}/quick.json
     Returns: { username, full_name, location, headline, followers_count, following_count, website }
     Real name + location + headline + website KEYLESS!

  3. Pixiv (Japanese art platform — keyless!):
     GET https://www.pixiv.net/en/users/{userId}
     Needs numeric ID, not handle — SKIP direct, but og: check possible

  4. Artforum (art magazine — keyless!):
     Critic profiles

  5. Myspace (mostly dead but profile pages still exist — keyless!):
     GET https://myspace.com/{handle}
     og:title: "{Full Name} - MySpace" ← REAL NAME!
     Myspace was huge — old data!

  6. Newgrounds (animation/games — keyless!):
     GET https://www.newgrounds.com/portal/view/{handle}

  7. Redbubble (already in ecommerce_intel.py) — SKIP

  8. Zazzle (keyless!):
     GET https://www.zazzle.com/{handle}
     og:title: "{handle}'s Zazzle Store"

  9. Threadless (design — keyless!):
     GET https://www.threadless.com/@{handle}
     og:title: "{Full Name} - Threadless" ← REAL NAME!

  10. TurboSquid (3D models — keyless!):
       GET https://www.turbosquid.com/Search/Artists/{handle}
       Keyless 3D artist profiles

  11. Sketchfab (3D models — keyless!):
       GET https://sketchfab.com/{handle}
       og:title: "{Full Name} - Sketchfab" ← REAL NAME!

  12. itch.io (indie games — keyless!):
       GET https://{handle}.itch.io
       og:title: "{handle}" (sometimes real name)

  13. Artfight (annual art event — keyless!):
       GET https://artfight.net/~{handle}
       Artists with real names in bios

  14. Twitter Art RT accounts (search) — SKIP

STRATEGY: ArtStation API (real name + location + headline keyless!), DeviantArt og:, Sketchfab og:
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def art_design_intel(client: Client, seed: str) -> ModuleResult:
    """Art/design intel: ArtStation API (real name + location + headline!), DeviantArt, Sketchfab."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="art_design_intel: no handle")

    findings: list[Finding] = []

    # 1. ArtStation API (keyless! — real name + location + headline!)
    try:
        as_data = await client.get_json(
            "https://www.artstation.com/users/" + handle + "/quick.json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(as_data, dict) and as_data.get("full_name"):
            as_name = as_data.get("full_name") or ""
            as_loc = as_data.get("location") or ""
            as_headline = as_data.get("headline") or ""
            as_website = as_data.get("website") or ""
            as_followers = as_data.get("followers_count") or 0

            emit = None
            if as_website:
                domain_m = re.search(r'https?://([^/?#]+)', as_website)
                if domain_m:
                    emit = {"kind": "domain", "value": domain_m.group(1)}

            findings.append(Finding(
                kind="identity", source="art_design_intel",
                title="ArtStation: @" + handle + " → " + as_name
                      + (" (" + as_loc + ")" if as_loc else ""),
                url="https://www.artstation.com/" + handle,
                snippet="ArtStation: handle=" + handle
                        + " name=" + as_name
                        + (" loc=" + as_loc if as_loc else "")
                        + (" headline=" + as_headline[:30] if as_headline else "")
                        + (" website=" + as_website[:30] if as_website else "")
                        + (" followers=" + str(as_followers) if as_followers else ""),
                evidence="api_check", tier=1,
                data={"class": "identity", "platform": "artstation",
                      "value": handle,
                      "real_name": as_name,
                      "location": as_loc,
                      "headline": as_headline,
                      "website": as_website},
                emit_lead=emit,
            ))
    except Exception:
        pass

    # 2. DeviantArt (real name!)
    try:
        da_resp = await client.get(
            "https://www.deviantart.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if da_resp.status_code == 200:
            html2 = da_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            da_name = re.sub(r'\s+on\s+DeviantArt.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if da_name and da_name.lower() != handle.lower() and "deviantart" not in da_name.lower():
                findings.append(Finding(
                    kind="identity", source="art_design_intel",
                    title="DeviantArt: @" + handle + " → " + da_name,
                    url="https://www.deviantart.com/" + handle,
                    snippet="DeviantArt: handle=" + handle + " name=" + da_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "deviantart",
                          "value": handle,
                          "real_name": da_name},
                ))
    except Exception:
        pass

    # 3. Sketchfab (3D models — real name!)
    try:
        sf_resp = await client.get(
            "https://sketchfab.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sf_resp.status_code == 200:
            html3 = sf_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            sf_name = re.sub(r'\s*[-–]\s*Sketchfab.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if sf_name and sf_name.lower() != handle.lower() and "sketchfab" not in sf_name.lower():
                findings.append(Finding(
                    kind="identity", source="art_design_intel",
                    title="Sketchfab: @" + handle + " → " + sf_name,
                    url="https://sketchfab.com/" + handle,
                    snippet="Sketchfab: handle=" + handle + " name=" + sf_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "sketchfab",
                          "value": handle,
                          "real_name": sf_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="art_design_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
