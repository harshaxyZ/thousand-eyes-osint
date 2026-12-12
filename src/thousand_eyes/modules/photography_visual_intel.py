"""Photography and visual arts platform intelligence.

Photographers expose real names, locations, gear, and style through photo platforms.

Sources:
  1. 500px (already in photo_platform_intel.py) — SKIP
  2. Unsplash (already in photo_platform_intel.py) — SKIP
  3. SmugMug (already in photo_platform_intel.py) — SKIP
  4. Flickr (keyless! — real name!):
     GET https://www.flickr.com/people/{handle}
     og:title: "{Full Name} | Flickr" ← REAL NAME!
     Shows: location, groups, photosets
  5. EyeEm (keyless! — real name!):
     GET https://www.eyeem.com/u/{handle}
     og:title: "{Full Name} - EyeEm" ← REAL NAME!
  6. Viewbug (keyless! — real name!):
     GET https://www.viewbug.com/member/{handle}
     og:title: "{Full Name} - ViewBug" ← REAL NAME!
     Shows: gear, awards
  7. 1x (fine art — keyless! — real name!):
     GET https://1x.com/member/{handle}
     og:title: "{Full Name} - 1x" ← REAL NAME!
     Curated fine art photography
  8. Fotolia (now Adobe Stock — keyless!):
     Profiles at Adobe Stock require ID
  9. iStockPhoto (keyless!):
     Profiles not at standard URLs
  10. Shutterstock (keyless! — real name!):
       GET https://www.shutterstock.com/g/{handle}
       og:title: "{Full Name} - Photos, Images, Vectors, Video, Music" ← REAL NAME!
       Shows: image count, downloads
  11. Getty Images (keyless! — real name!):
       GET https://www.gettyimages.com/photos/{handle}
       og:title: "{handle} - Getty Images" (not real name usually)
  12. Alamy (keyless! — real name!):
       GET https://www.alamy.com/stock-photo/{handle}
       Requires search not handle
  13. Pixabay (keyless!):
       GET https://pixabay.com/users/{handle}
       og:title: "{handle}'s profile - Pixabay" (not real name usually)

STRATEGY: Flickr (real name + location!), Viewbug (real name + gear!), Shutterstock contributor
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def photography_visual_intel(client: Client, seed: str) -> ModuleResult:
    """Photography intel: Flickr (real name!), Viewbug (real name!), Shutterstock contributor."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="photography_visual_intel: no handle")

    findings: list[Finding] = []

    # 1. Flickr (real name + location!)
    try:
        fl_resp = await client.get(
            "https://www.flickr.com/people/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fl_resp.status_code == 200:
            html = fl_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            fl_name = re.sub(r'\s*\|\s*Flickr.*$', '', og_title, flags=re.IGNORECASE).strip()

            if fl_name and fl_name.lower() != handle.lower() and "flickr" not in fl_name.lower():
                findings.append(Finding(
                    kind="identity", source="photography_visual_intel",
                    title="Flickr: @" + handle + " → " + fl_name,
                    url="https://www.flickr.com/people/" + handle,
                    snippet="Flickr: handle=" + handle + " name=" + fl_name + " [location + groups]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "flickr",
                          "value": handle, "real_name": fl_name},
                ))
    except Exception:
        pass

    # 2. ViewBug (real name + gear!)
    try:
        vb_resp = await client.get(
            "https://www.viewbug.com/member/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vb_resp.status_code == 200:
            html2 = vb_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            vb_name = re.sub(r'\s*[-–]\s*ViewBug.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if vb_name and vb_name.lower() != handle.lower() and "viewbug" not in vb_name.lower():
                findings.append(Finding(
                    kind="identity", source="photography_visual_intel",
                    title="ViewBug: @" + handle + " → " + vb_name,
                    url="https://www.viewbug.com/member/" + handle,
                    snippet="ViewBug: handle=" + handle + " name=" + vb_name + " [gear + awards]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "viewbug",
                          "value": handle, "real_name": vb_name},
                ))
    except Exception:
        pass

    # 3. Shutterstock contributor (real name!)
    try:
        ss_resp = await client.get(
            "https://www.shutterstock.com/g/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ss_resp.status_code == 200:
            html3 = ss_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ss_name = re.sub(r'\s*[-–]\s*(?:Photos,\s*Images|Shutterstock).*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ss_name and ss_name.lower() != handle.lower() and "shutterstock" not in ss_name.lower():
                findings.append(Finding(
                    kind="identity", source="photography_visual_intel",
                    title="Shutterstock: @" + handle + " → " + ss_name,
                    url="https://www.shutterstock.com/g/" + handle,
                    snippet="Shutterstock: handle=" + handle + " name=" + ss_name + " [stock photographer]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "shutterstock",
                          "value": handle, "real_name": ss_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="photography_visual_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
