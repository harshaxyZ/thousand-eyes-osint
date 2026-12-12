"""Art, design, and creative portfolio platform intelligence.

Artists and designers expose real identities through creative portfolio platforms.

Sources:
  1. DeviantArt (keyless! — real name!):
     GET https://www.deviantart.com/{handle}
     og:title: "{Full Name} - DeviantArt" ← REAL NAME!
     Shows: gallery, watchers, real name!
  2. ArtStation (already in photography_visual_intel.py) — SKIP
  3. Dribbble (already in photography_visual_intel.py) — SKIP
  4. Behance (already in photography_visual_intel.py) — SKIP
  5. Society6 (keyless! — real name!):
     GET https://society6.com/{handle}
     og:title: "{Full Name} - Society6" ← REAL NAME!
     Shows: art prints, products
  6. Redbubble (keyless! — real name!):
     GET https://www.redbubble.com/people/{handle}/shop
     og:title: "{Full Name} - Redbubble" ← REAL NAME!
     Shows: art print store
  7. Zazzle (keyless! — real name!):
     GET https://www.zazzle.com/{handle}
     og:title: "{Full Name} - Zazzle" ← REAL NAME!
     Shows: custom product store
  8. Spoonflower (keyless! — real name!):
     GET https://www.spoonflower.com/profiles/{handle}
     og:title: "{Full Name} - Spoonflower" ← REAL NAME!
     Shows: fabric designs
  9. Threadless (keyless! — real name!):
     GET https://www.threadless.com/@{handle}
     og:title: "{Full Name} - Threadless" ← REAL NAME!
  10. Teepublic (keyless!):
       Not profile-based by standard username
  11. Displate (keyless! — real name!):
       GET https://displate.com/@{handle}
       og:title: "{Full Name} - Displate" ← REAL NAME!
       Shows: metal posters

STRATEGY: DeviantArt (real name!), Society6 (real name!), Redbubble (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def art_design_intel(client: Client, seed: str) -> ModuleResult:
    """Art/design intel: DeviantArt (real name!), Society6 (real name!), Redbubble (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="art_design_intel: no handle")

    findings: list[Finding] = []

    # 1. DeviantArt (real name + gallery!)
    try:
        da_resp = await client.get(
            "https://www.deviantart.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if da_resp.status_code == 200:
            html = da_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            da_name = re.sub(r'\s*[-–]\s*DeviantArt.*$', '', og_title, flags=re.IGNORECASE).strip()

            if da_name and da_name.lower() != handle.lower() and "deviantart" not in da_name.lower():
                findings.append(Finding(
                    kind="identity", source="art_design_intel",
                    title="DeviantArt: @" + handle + " → " + da_name,
                    url="https://www.deviantart.com/" + handle,
                    snippet="DeviantArt: handle=" + handle + " name=" + da_name + " [art gallery + watchers]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "deviantart",
                          "value": handle, "real_name": da_name},
                ))
    except Exception:
        pass

    # 2. Society6 (art prints — real name!)
    try:
        s6_resp = await client.get(
            "https://society6.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if s6_resp.status_code == 200:
            html2 = s6_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            s6_name = re.sub(r'\s*[-–]\s*Society6.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if s6_name and s6_name.lower() != handle.lower() and "society6" not in s6_name.lower():
                findings.append(Finding(
                    kind="identity", source="art_design_intel",
                    title="Society6: @" + handle + " → " + s6_name,
                    url="https://society6.com/" + handle,
                    snippet="Society6: handle=" + handle + " name=" + s6_name + " [art print store]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "society6",
                          "value": handle, "real_name": s6_name},
                ))
    except Exception:
        pass

    # 3. Redbubble (art print store — real name!)
    try:
        rb_resp = await client.get(
            "https://www.redbubble.com/people/" + handle + "/shop",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rb_resp.status_code == 200:
            html3 = rb_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            rb_name = re.sub(r'\s*[-–]\s*Redbubble.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if rb_name and rb_name.lower() != handle.lower() and "redbubble" not in rb_name.lower():
                findings.append(Finding(
                    kind="identity", source="art_design_intel",
                    title="Redbubble: @" + handle + " → " + rb_name,
                    url="https://www.redbubble.com/people/" + handle + "/shop",
                    snippet="Redbubble: handle=" + handle + " name=" + rb_name + " [art store + products]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "redbubble",
                          "value": handle, "real_name": rb_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="art_design_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
