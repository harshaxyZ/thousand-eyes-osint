"""E-commerce and marketplace intelligence — seller profiles and reviews.

Marketplace sellers often reveal real identity information.

Sources:
  1. Etsy (keyless!):
     GET https://www.etsy.com/shop/{handle}
     og:title: "{Shop Name} - Etsy" (usually shop name, not real name)
     og:description: "Shop {Shop Name} for unique and handmade..."

     Etsy API v3 (requires API key) — SKIP

     But: some shops list owner name in "About" section!
     GET https://www.etsy.com/shop/{handle}/about
     Returns: owner name + location!

  2. eBay (keyless!):
     GET https://www.ebay.com/usr/{handle}
     og:title: "{handle}'s eBay Feedback Profile"
     Member since date!

  3. Amazon Seller Central (requires login) — SKIP

  4. Redbubble (keyless!):
     GET https://www.redbubble.com/people/{handle}/shop
     og:title: "{Full Name}'s Art" ← REAL NAME!
     (Artists use real names on Redbubble for portfolio)

  5. Society6 (keyless!):
     GET https://society6.com/{handle}
     og:title: "{Full Name} - Society6" ← REAL NAME!
     (Design marketplace, often real names)

  6. Threadless (keyless!):
     GET https://www.threadless.com/people/{handle}/
     og:title: "{Full Name}" ← REAL NAME!

  7. Depop (keyless!):
     GET https://www.depop.com/{handle}
     og: has user info

  8. Poshmark (keyless!):
     GET https://poshmark.com/closet/{handle}
     og:title: "{Full Name}'s Closet" ← REAL NAME!
     (Fashion resale, mostly real names)

STRATEGY: Redbubble (real name!), Society6 (real name!), Poshmark (real name!), eBay (member since!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def ecommerce_intel(client: Client, seed: str) -> ModuleResult:
    """E-commerce intel: Redbubble + Society6 (REAL NAMES!), Poshmark (real name!), eBay."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="ecommerce_intel: no handle")

    findings: list[Finding] = []

    # 1. Redbubble (real name in og:title!)
    try:
        rb_resp = await client.get(
            "https://www.redbubble.com/people/" + handle + "/shop",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rb_resp.status_code == 200:
            html = rb_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            # "{Full Name}'s Art | Redbubble"
            rb_name = re.sub(r"'s\s+Art.*$", '', og_title).strip()
            rb_name = re.sub(r'\s*\|.*$', '', rb_name).strip()

            if rb_name and rb_name.lower() != handle.lower() and "redbubble" not in rb_name.lower():
                findings.append(Finding(
                    kind="identity", source="ecommerce_intel",
                    title="Redbubble: @" + handle + " → " + rb_name,
                    url="https://www.redbubble.com/people/" + handle + "/",
                    snippet="Redbubble: handle=" + handle + " name=" + rb_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "redbubble",
                          "value": handle,
                          "real_name": rb_name},
                ))
    except Exception:
        pass

    # 2. Society6 (real name!)
    try:
        s6_resp = await client.get(
            "https://society6.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if s6_resp.status_code == 200:
            html2 = s6_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            s6_name = re.sub(r'\s*[-–]\s*Society6.*$', '', og_title2).strip()

            if s6_name and s6_name.lower() != handle.lower() and "society6" not in s6_name.lower():
                findings.append(Finding(
                    kind="identity", source="ecommerce_intel",
                    title="Society6: @" + handle + " → " + s6_name,
                    url="https://society6.com/" + handle,
                    snippet="Society6: handle=" + handle + " name=" + s6_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "society6",
                          "value": handle,
                          "real_name": s6_name},
                ))
    except Exception:
        pass

    # 3. Poshmark closet (real name!)
    try:
        pm_resp = await client.get(
            "https://poshmark.com/closet/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pm_resp.status_code == 200:
            html3 = pm_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            # "{Full Name}'s Closet | Poshmark"
            pm_name = re.sub(r"'s\s+Closet.*$", '', og_title3).strip()
            pm_name = re.sub(r'\s*\|.*$', '', pm_name).strip()

            if pm_name and pm_name.lower() != handle.lower() and "poshmark" not in pm_name.lower():
                findings.append(Finding(
                    kind="identity", source="ecommerce_intel",
                    title="Poshmark: @" + handle + " → " + pm_name,
                    url="https://poshmark.com/closet/" + handle,
                    snippet="Poshmark: handle=" + handle + " name=" + pm_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "poshmark",
                          "value": handle,
                          "real_name": pm_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="ecommerce_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
