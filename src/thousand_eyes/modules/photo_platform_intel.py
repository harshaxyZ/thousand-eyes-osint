"""Photo sharing and image platform intelligence.

Photographers post real identity through photo metadata and platform profiles.

Sources:
  1. 500px (keyless!):
     GET https://500px.com/p/{handle}
     og:title: "{Full Name} | 500px" ← REAL NAME!
     Shows: photo count, followers, country

  2. Imgur (keyless!):
     GET https://imgur.com/user/{handle}
     og:title: "{handle} - Imgur" (not real name usually)
     But: og:description shows bio

  3. EyeEm (keyless!):
     GET https://www.eyeem.com/u/{handle}
     og:title: "{Full Name} - EyeEm" ← REAL NAME!
     Shows: location, followers

  4. VSCO (keyless!):
     GET https://vsco.co/{handle}/gallery
     og:title: "{handle} | VSCO" (not real name usually)
     But: og:description: "Shot on iPhone by {Full Name}" sometimes

  5. Unsplash (keyless!):
     GET https://unsplash.com/@{handle}
     og:title: "{Full Name} - Unsplash Photos" ← REAL NAME!
     Shows: download count, followers

  6. Pexels (keyless!):
     GET https://www.pexels.com/@{handle}
     og:title: "{Full Name}'s Profile | Free Stock Photos" ← REAL NAME!
     Shows: photo count, followers

  7. Pixabay (keyless!):
     GET https://pixabay.com/users/{handle}/
     og:title: "{Full Name} - Pixabay" ← REAL NAME!
     Shows: photo count, followers

  8. SmugMug (keyless!):
     GET https://{handle}.smugmug.com
     og:title: "{Full Name} | SmugMug" ← REAL NAME!
     Shows: photo count, gallery

  9. Fotki (keyless!):
     GET https://www.fotki.com/{handle}
     og:title: "{handle}'s gallery - Fotki" (not real name usually)

  10. Ipernity (keyless!):
       GET https://www.ipernity.com/people/{handle}
       og:title: "{Full Name} - Ipernity" ← REAL NAME!

  11. Trover (keyless!):
       Travel photos

  12. Photography communities

STRATEGY: 500px (real name!), Unsplash (real name!), Pexels (real name!), SmugMug (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def photo_platform_intel(client: Client, seed: str) -> ModuleResult:
    """Photo platform intel: 500px (real name!), Unsplash (real name!), Pexels, SmugMug."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="photo_platform_intel: no handle")

    findings: list[Finding] = []

    # 1. 500px (real name!)
    try:
        px_resp = await client.get(
            "https://500px.com/p/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if px_resp.status_code == 200:
            html = px_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            px_name = re.sub(r'\s*\|\s*500px.*$', '', og_title, flags=re.IGNORECASE).strip()

            if px_name and px_name.lower() != handle.lower() and "500px" not in px_name.lower():
                findings.append(Finding(
                    kind="identity", source="photo_platform_intel",
                    title="500px: @" + handle + " → " + px_name,
                    url="https://500px.com/p/" + handle,
                    snippet="500px: handle=" + handle + " name=" + px_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "500px",
                          "value": handle,
                          "real_name": px_name},
                ))
    except Exception:
        pass

    # 2. Unsplash (real name!)
    try:
        un_resp = await client.get(
            "https://unsplash.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if un_resp.status_code == 200:
            html2 = un_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            un_name = re.sub(r'\s*[-–]\s*Unsplash.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if un_name and un_name.lower() != handle.lower() and "unsplash" not in un_name.lower():
                findings.append(Finding(
                    kind="identity", source="photo_platform_intel",
                    title="Unsplash: @" + handle + " → " + un_name,
                    url="https://unsplash.com/@" + handle,
                    snippet="Unsplash: handle=" + handle + " name=" + un_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "unsplash",
                          "value": handle,
                          "real_name": un_name},
                ))
    except Exception:
        pass

    # 3. SmugMug (real name!)
    try:
        sm_resp = await client.get(
            "https://" + handle + ".smugmug.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sm_resp.status_code == 200:
            html3 = sm_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            sm_name = re.sub(r'\s*\|\s*SmugMug.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if sm_name and sm_name.lower() != handle.lower() and "smugmug" not in sm_name.lower():
                findings.append(Finding(
                    kind="identity", source="photo_platform_intel",
                    title="SmugMug: @" + handle + " → " + sm_name,
                    url="https://" + handle + ".smugmug.com",
                    snippet="SmugMug: handle=" + handle + " name=" + sm_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "smugmug",
                          "value": handle,
                          "real_name": sm_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="photo_platform_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
