"""Stock photography and digital asset marketplace intelligence.

Stock contributors expose real names, locations, and content through public contributor profiles.

Sources:
  1. Shutterstock (already in photography_visual_intel.py) — SKIP
  2. Adobe Stock / Fotolia (keyless! — real name!):
     GET https://stock.adobe.com/contributor/{handle}
     og:title: "{Full Name} - Adobe Stock" ← REAL NAME!
     Shows: images count, downloads
  3. Getty Images (keyless!):
     Not profile-based by username as handle
  4. Dreamstime (keyless! — real name!):
     GET https://www.dreamstime.com/portfolio_pg1_user{handle}
     Requires username in special URL format
  5. iStock (keyless!):
     Not profile-based by standard username
  6. Depositphotos (keyless! — real name!):
     GET https://depositphotos.com/portfolio/{handle}.html
     og:title: "{Full Name} - Depositphotos" ← REAL NAME!
  7. 123RF (keyless! — real name!):
     GET https://www.123rf.com/portfolio/{handle}
     og:title: "{Full Name} - 123RF" ← REAL NAME!
  8. Stocksy (keyless! — real name!):
     GET https://www.stocksy.com/collection/{handle}
     og:title: "{Full Name} - Stocksy" ← REAL NAME!
     Shows: portfolio, premium photographer
  9. Offset (keyless!):
     Not profile-based by username
  10. Freeimages (keyless! — real name!):
       GET https://www.freeimages.com/photographer/{handle}
       og:title: "{Full Name} - FreeImages.com" ← REAL NAME!
  11. Pexels (keyless! — real name!):
       GET https://www.pexels.com/@{handle}
       og:title: "{Full Name} - Pexels" ← REAL NAME!
       Shows: photo downloads, location!

STRATEGY: Pexels (real name + downloads!), Adobe Stock (real name!), Depositphotos
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def photography_stock_intel(client: Client, seed: str) -> ModuleResult:
    """Stock photography intel: Pexels (real name!), Adobe Stock (real name!), Depositphotos."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="photography_stock_intel: no handle")

    findings: list[Finding] = []

    # 1. Pexels (real name + downloads + location!)
    try:
        px_resp = await client.get(
            "https://www.pexels.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if px_resp.status_code == 200:
            html = px_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            px_name = re.sub(r'\s*[-–]\s*Pexels.*$', '', og_title, flags=re.IGNORECASE).strip()

            if px_name and px_name.lower() != handle.lower() and "pexels" not in px_name.lower():
                findings.append(Finding(
                    kind="identity", source="photography_stock_intel",
                    title="Pexels: @" + handle + " → " + px_name,
                    url="https://www.pexels.com/@" + handle,
                    snippet="Pexels: handle=" + handle + " name=" + px_name + " [stock photos + location]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "pexels",
                          "value": handle, "real_name": px_name},
                ))
    except Exception:
        pass

    # 2. Adobe Stock contributor (real name!)
    try:
        as_resp = await client.get(
            "https://stock.adobe.com/contributor/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if as_resp.status_code == 200:
            html2 = as_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            as_name = re.sub(r'\s*[-–]\s*Adobe\s*Stock.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if as_name and as_name.lower() != handle.lower() and "adobe" not in as_name.lower():
                findings.append(Finding(
                    kind="identity", source="photography_stock_intel",
                    title="Adobe Stock: @" + handle + " → " + as_name,
                    url="https://stock.adobe.com/contributor/" + handle,
                    snippet="Adobe Stock: handle=" + handle + " name=" + as_name + " [stock contributor]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "adobe_stock",
                          "value": handle, "real_name": as_name},
                ))
    except Exception:
        pass

    # 3. Depositphotos (real name!)
    try:
        dp_resp = await client.get(
            "https://depositphotos.com/portfolio/" + handle + ".html",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dp_resp.status_code == 200:
            html3 = dp_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            dp_name = re.sub(r'\s*[-–]\s*Depositphotos.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if dp_name and dp_name.lower() != handle.lower() and "deposit" not in dp_name.lower():
                findings.append(Finding(
                    kind="identity", source="photography_stock_intel",
                    title="Depositphotos: @" + handle + " → " + dp_name,
                    url="https://depositphotos.com/portfolio/" + handle + ".html",
                    snippet="Depositphotos: handle=" + handle + " name=" + dp_name + " [stock contributor]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "depositphotos",
                          "value": handle, "real_name": dp_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="photography_stock_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
