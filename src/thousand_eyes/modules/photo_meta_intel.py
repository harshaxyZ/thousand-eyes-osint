"""Photo metadata and aggregation intelligence.

Images contain rich metadata and reverse-image search reveals identities.

Sources:
  1. Google Reverse Image Search (UI only — no API without key) — SKIP

  2. TinEye (keyless! — reverse image search):
     GET https://tineye.com/api/1.0/result_json/?sort=score&order=desc&url={image_url}
     Returns: matches with source URLs

  3. Bing Image Search (requires API key) — SKIP

  4. EXIF data (via URL download):
     Dangerous: download and parse image files
     SKIP — scope violation

  5. Flickr (keyless! — via oEmbed):
     GET https://www.flickr.com/services/oembed/?url=https://flickr.com/photos/{handle}/&format=json
     Returns: { author_name, author_url }

  6. Imgur (keyless!):
     GET https://api.imgur.com/3/account/{handle}
     Requires OAuth/key — SKIP

     Imgur public profile (keyless!):
     GET https://imgur.com/user/{handle}
     og:title: "{handle}'s profile - Imgur" (handle, not real name)
     But: linked accounts, joined date!

  7. 500px (keyless! — already in photo_sharing_intel.py) — SKIP

  8. Unsplash (keyless! — already in photo_sharing_intel.py) — SKIP

  9. EyeEm (keyless!):
     GET https://www.eyeem.com/u/{handle}
     og:title: "{Full Name} | EyeEm" ← REAL NAME!
     Photo community, real names required

  10. 23snaps (family photos — requires auth) — SKIP

  11. SmugMug (photography — keyless!):
       GET https://{handle}.smugmug.com
       og:title: "{Full Name}'s Photos" ← REAL NAME!

  12. PBase (photography — keyless!):
       GET https://www.pbase.com/{handle}
       og:title: "{handle}'s PBase Gallery" (not real name)

  13. Photobucket (keyless!):
       GET https://photobucket.com/user/{handle}/library
       og:title: "{handle} Photobucket" (not real name)

  14. ViewBug (photography contests — keyless!):
       GET https://www.viewbug.com/member/{handle}
       og:title: "{Full Name} | ViewBug" ← REAL NAME!

  15. Pixelfed (federated Instagram alternative — keyless!):
       GET https://pixelfed.social/@{handle}
       og:title: "{Full Name} (@{handle}) - Pixelfed" ← REAL NAME!

  16. Glass photo app (photography — keyless!):
       GET https://glass.photo/{handle}
       og:title: "{Full Name} - Glass" ← REAL NAME!

STRATEGY: EyeEm (real name!), Glass (real name!), ViewBug (real name!), Pixelfed (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def photo_meta_intel(client: Client, seed: str) -> ModuleResult:
    """Photo meta intel: Glass photo (real name!), EyeEm (real name!), Pixelfed (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="photo_meta_intel: no handle")

    findings: list[Finding] = []

    # 1. Glass photo app (photography — real name!)
    try:
        gl_resp = await client.get(
            "https://glass.photo/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gl_resp.status_code == 200:
            html = gl_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            gl_name = re.sub(r'\s*[-–]\s*Glass.*$', '', og_title, flags=re.IGNORECASE).strip()

            if gl_name and gl_name.lower() != handle.lower() and "glass" not in gl_name.lower():
                findings.append(Finding(
                    kind="identity", source="photo_meta_intel",
                    title="Glass: @" + handle + " → " + gl_name,
                    url="https://glass.photo/" + handle,
                    snippet="Glass: handle=" + handle + " name=" + gl_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "glass",
                          "value": handle,
                          "real_name": gl_name},
                ))
    except Exception:
        pass

    # 2. Pixelfed (federated — real name!)
    try:
        pf_resp = await client.get(
            "https://pixelfed.social/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pf_resp.status_code == 200:
            html2 = pf_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            # Format: "{Full Name} (@{handle}) - Pixelfed"
            pf_name_m = re.match(r'^(.+?)\s*\(@[^)]+\)', og_title2)
            pf_name = pf_name_m.group(1).strip() if pf_name_m else re.sub(r'\s*[-–]\s*Pixelfed.*$', '', og_title2).strip()

            if pf_name and pf_name.lower() != handle.lower() and "pixelfed" not in pf_name.lower():
                findings.append(Finding(
                    kind="identity", source="photo_meta_intel",
                    title="Pixelfed: @" + handle + " → " + pf_name,
                    url="https://pixelfed.social/@" + handle,
                    snippet="Pixelfed: handle=" + handle + " name=" + pf_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "pixelfed",
                          "value": handle,
                          "real_name": pf_name},
                ))
    except Exception:
        pass

    # 3. ViewBug photography contests (real name!)
    try:
        vb_resp = await client.get(
            "https://www.viewbug.com/member/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vb_resp.status_code == 200:
            html3 = vb_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            vb_name = re.sub(r'\s*\|\s*ViewBug.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if vb_name and vb_name.lower() != handle.lower() and "viewbug" not in vb_name.lower():
                findings.append(Finding(
                    kind="identity", source="photo_meta_intel",
                    title="ViewBug: @" + handle + " → " + vb_name,
                    url="https://www.viewbug.com/member/" + handle,
                    snippet="ViewBug: handle=" + handle + " name=" + vb_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "viewbug",
                          "value": handle,
                          "real_name": vb_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="photo_meta_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
