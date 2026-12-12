"""E-commerce seller and marketplace identity intelligence.

Online sellers expose real names, businesses, and locations through public storefronts.

Sources:
  1. Etsy (already in etsy_gumroad arm) — SKIP

  2. eBay (keyless! — real name!):
     GET https://www.ebay.com/usr/{handle}
     og:title: "{handle} eBay Store | eBay" (not always real name)
     But member-info has real name sometimes

  3. Amazon (seller profiles — keyless!):
     GET https://www.amazon.com/s?me={handle}&marketplaceID=ATVPDKIKX0DER
     Requires seller ID not handle

  4. Poshmark (keyless! — real name!):
     GET https://poshmark.com/closet/{handle}
     og:title: "{Full Name}'s Closet | Poshmark" ← REAL NAME!
     Shows: location, items sold

  5. Mercari (keyless! — real name!):
     GET https://www.mercari.com/u/{id}
     Requires numeric user ID

  6. Depop (keyless! — real name!):
     GET https://www.depop.com/{handle}
     og:title: "{Full Name} (@{handle}) - Depop" ← REAL NAME!
     Shows: location, reviews

  7. Vinted (keyless! — real name!):
     GET https://www.vinted.com/member/{id}/profile
     Requires numeric ID

  8. StockX (keyless!):
     GET https://stockx.com/seller/{handle}
     og:title: "{handle} - StockX Seller Profile"

  9. Grailed (keyless! — real name!):
     GET https://www.grailed.com/{handle}
     og:title: "{Full Name} | Grailed" ← REAL NAME (often)!

  10. ThreadUp (keyless!):
       Not public profile per username

  11. Reverb (music gear — keyless! — real name!):
       GET https://reverb.com/shop/{handle}
       og:title: "{Full Name} - Reverb" ← REAL NAME!
       Shows: location, instruments sold!

STRATEGY: Poshmark (real name + location!), Depop (real name!), Reverb (music gear seller!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def ecommerce_seller_intel(client: Client, seed: str) -> ModuleResult:
    """E-commerce seller intel: Poshmark (real name!), Depop (real name!), Reverb (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="ecommerce_seller_intel: no handle")

    findings: list[Finding] = []

    # 1. Poshmark (real name + location!)
    try:
        pm_resp = await client.get(
            "https://poshmark.com/closet/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pm_resp.status_code == 200:
            html = pm_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            pm_name = re.sub(r"[‘’']\s*s\s+Closet\s*\|.*$", '', og_title, flags=re.IGNORECASE).strip()
            pm_name = re.sub(r'\s*\|\s*Poshmark.*$', '', pm_name, flags=re.IGNORECASE).strip()

            if pm_name and pm_name.lower() != handle.lower() and "poshmark" not in pm_name.lower():
                findings.append(Finding(
                    kind="identity", source="ecommerce_seller_intel",
                    title="Poshmark: @" + handle + " → " + pm_name,
                    url="https://poshmark.com/closet/" + handle,
                    snippet="Poshmark seller: handle=" + handle + " name=" + pm_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "poshmark",
                          "value": handle, "real_name": pm_name},
                ))
    except Exception:
        pass

    # 2. Depop (real name!)
    try:
        dp_resp = await client.get(
            "https://www.depop.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dp_resp.status_code == 200:
            html2 = dp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            dp_name = re.sub(r'\s*\(@[^)]+\)\s*[-–]\s*Depop.*$', '', og_title2, flags=re.IGNORECASE).strip()
            dp_name = re.sub(r'\s*[-–]\s*Depop.*$', '', dp_name, flags=re.IGNORECASE).strip()

            if dp_name and dp_name.lower() != handle.lower() and "depop" not in dp_name.lower():
                findings.append(Finding(
                    kind="identity", source="ecommerce_seller_intel",
                    title="Depop: @" + handle + " → " + dp_name,
                    url="https://www.depop.com/" + handle,
                    snippet="Depop seller: handle=" + handle + " name=" + dp_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "depop",
                          "value": handle, "real_name": dp_name},
                ))
    except Exception:
        pass

    # 3. Reverb (music gear seller — real name!)
    try:
        rv_resp = await client.get(
            "https://reverb.com/shop/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rv_resp.status_code == 200:
            html3 = rv_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            rv_name = re.sub(r'\s*[-–]\s*Reverb.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if rv_name and rv_name.lower() != handle.lower() and "reverb" not in rv_name.lower():
                findings.append(Finding(
                    kind="identity", source="ecommerce_seller_intel",
                    title="Reverb: @" + handle + " → " + rv_name,
                    url="https://reverb.com/shop/" + handle,
                    snippet="Reverb music gear seller: handle=" + handle + " name=" + rv_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "reverb",
                          "value": handle, "real_name": rv_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="ecommerce_seller_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
