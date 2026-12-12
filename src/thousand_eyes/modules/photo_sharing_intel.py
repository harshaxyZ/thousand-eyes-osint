"""Photo sharing platform intelligence — Flickr, 500px, and Unsplash.

Professional photographers often use real names on photo platforms.

Sources:
  1. Flickr (keyless! — og: tags):
     GET https://www.flickr.com/people/{handle}/
     og:title: "{Full Name} | Flickr" ← REAL NAME!
     og:description: photo count, contacts

     Flickr API (keyless! for public data):
     GET https://api.flickr.com/services/rest/?method=flickr.urls.lookupUser&url=https://www.flickr.com/photos/{handle}/&format=json&nojsoncallback=1
     Returns: user ID → then get profile:
     GET https://api.flickr.com/services/rest/?method=flickr.profile.getProfile&user_id={id}&format=json&nojsoncallback=1
     Returns: occupation, hometown, city, country, website! (requires login)

     But: no API key needed for basic lookups on current API endpoint:
     GET https://api.flickr.com/services/rest/?method=flickr.people.findByUrl&url=https://www.flickr.com/photos/{handle}&format=json&nojsoncallback=1

  2. 500px (keyless! — og: tags):
     GET https://500px.com/p/{handle}
     og:title: "{Full Name} | 500px" ← REAL NAME!
     og:description: photo count, followers

  3. Unsplash (keyless! — og: tags):
     GET https://unsplash.com/@{handle}
     og:title: "{Full Name} - Unsplash" ← REAL NAME!
     og:description: photo downloads (reveals professional photographer)

  4. Pexels (keyless!):
     GET https://www.pexels.com/@{handle}
     og:title: "{Full Name}" ← REAL NAME!

  5. EyeEm (closed/merged) — SKIP

  6. ViewBug (photography platform — keyless!):
     GET https://www.viewbug.com/member/{handle}

STRATEGY: Multiple photo platforms with real names in og:title
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def photo_sharing_intel(client: Client, seed: str) -> ModuleResult:
    """Photo sharing intel: Flickr + 500px + Unsplash (all use REAL NAMES in og:title!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="photo_sharing_intel: no handle")

    findings: list[Finding] = []

    # 1. Flickr
    try:
        fl_resp = await client.get(
            "https://www.flickr.com/people/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fl_resp.status_code == 200:
            html = fl_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            fl_name = re.sub(r'\s*\|\s*Flickr$', '', og_title).strip()

            if fl_name and fl_name.lower() != handle.lower() and "flickr" not in fl_name.lower():
                findings.append(Finding(
                    kind="identity", source="photo_sharing_intel",
                    title="Flickr: @" + handle + " → " + fl_name,
                    url="https://www.flickr.com/people/" + handle + "/",
                    snippet="Flickr: handle=" + handle + " name=" + fl_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "flickr",
                          "value": handle,
                          "real_name": fl_name},
                ))
    except Exception:
        pass

    # 2. 500px
    try:
        px_resp = await client.get(
            "https://500px.com/p/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if px_resp.status_code == 200:
            html2 = px_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            px_name = re.sub(r'\s*\|\s*500px$', '', og_title2).strip()

            if px_name and px_name.lower() != handle.lower() and "500px" not in px_name.lower():
                findings.append(Finding(
                    kind="identity", source="photo_sharing_intel",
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

    # 3. Unsplash
    try:
        un_resp = await client.get(
            "https://unsplash.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if un_resp.status_code == 200:
            html3 = un_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            og_desc3 = og_desc_m3.group(1).strip() if og_desc_m3 else ""
            un_name = re.sub(r'\s*[-–]\s*Unsplash$', '', og_title3).strip()

            if un_name and un_name.lower() != handle.lower() and "unsplash" not in un_name.lower():
                findings.append(Finding(
                    kind="identity", source="photo_sharing_intel",
                    title="Unsplash: @" + handle + " → " + un_name,
                    url="https://unsplash.com/@" + handle,
                    snippet="Unsplash: handle=" + handle
                            + " name=" + un_name
                            + (" desc=" + og_desc3[:40] if og_desc3 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "unsplash",
                          "value": handle,
                          "real_name": un_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="photo_sharing_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
