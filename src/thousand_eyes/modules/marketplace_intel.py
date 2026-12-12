"""Marketplace and e-commerce platform intelligence.

Sellers on marketplaces expose real identity through store listings.

Sources:
  1. Etsy (keyless!):
     GET https://www.etsy.com/shop/{handle}
     og:title: "{handle} - Etsy" (handle, not real name usually)
     But: og:description reveals owner first name!
     Pattern: "Hi! I'm {First Name}" in shop description

  2. eBay (keyless!):
     GET https://www.ebay.com/usr/{handle}
     og:title: "{handle} - eBay seller" (not real name)
     But: feedback profile may show real name

  3. Amazon (seller — requires auth for real identity) — SKIP

  4. Redbubble (keyless!):
     GET https://www.redbubble.com/people/{handle}
     og:title: "{Full Name} - Redbubble" ← REAL NAME!
     Shows: art count, design styles

  5. Society6 (keyless!):
     GET https://society6.com/{handle}
     og:title: "{Full Name} | Society6" ← REAL NAME!
     Shows: artist statement, work

  6. Threadless (keyless!):
     GET https://www.threadless.com/@{handle}
     og:title: "{Full Name} - Threadless" ← REAL NAME!

  7. Zazzle (keyless!):
     GET https://www.zazzle.com/{handle}
     og:title: "{handle}'s Store - Zazzle" (not real name)

  8. Spoonflower (keyless!):
     GET https://www.spoonflower.com/profiles/{handle}
     og:title: "{handle}'s shop - Spoonflower" (not real name)

  9. Gumroad (keyless!):
     GET https://{handle}.gumroad.com
     og:title: "{Full Name}" ← REAL NAME!
     (Already covered in portfolio_intel.py via Gumroad) — SKIP

  10. Sellfy (keyless!):
       GET https://sellfy.com/{handle}
       og:title: "{Full Name} | Sellfy" ← REAL NAME!

  11. Payhip (keyless!):
       GET https://payhip.com/{handle}
       og:title: "{Full Name} - Payhip" ← REAL NAME!

  12. Ko-fi shop (keyless! — already in volunteer_nonprofit_intel.py) — SKIP

  13. Depop (fashion resale — keyless!):
       GET https://www.depop.com/{handle}
       og:title: "{handle} | Depop" (not real name usually)
       But: og:description shows "Shop {First Name}'s items"

  14. Poshmark (keyless!):
       GET https://poshmark.com/closet/{handle}
       og:title: "{handle}'s Closet - Poshmark" (not real name)

  15. Vinted (EU fashion resale — keyless!):
       GET https://www.vinted.com/member/{handle}
       og:title: "{handle} | Vinted" (not real name)

  16. Mercari (keyless!):
       GET https://www.mercari.com/u/{handle}
       Requires login

  17. Reverb (music gear — keyless!):
       GET https://reverb.com/shop/{handle}
       og:title: "{handle} - Reverb" (not real name)
       But: seller profile may show real name

STRATEGY: Redbubble (real name!), Society6 (real name!), Sellfy (real name!), Payhip (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def marketplace_intel(client: Client, seed: str) -> ModuleResult:
    """Marketplace intel: Redbubble (real name!), Society6 (real name!), Sellfy, Payhip."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="marketplace_intel: no handle")

    findings: list[Finding] = []

    # 1. Redbubble (real name!)
    try:
        rb_resp = await client.get(
            "https://www.redbubble.com/people/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rb_resp.status_code == 200:
            html = rb_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            rb_name = re.sub(r'\s*[-–]\s*Redbubble.*$', '', og_title, flags=re.IGNORECASE).strip()

            if rb_name and rb_name.lower() != handle.lower() and "redbubble" not in rb_name.lower():
                findings.append(Finding(
                    kind="identity", source="marketplace_intel",
                    title="Redbubble: @" + handle + " → " + rb_name,
                    url="https://www.redbubble.com/people/" + handle,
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
            s6_name = re.sub(r'\s*\|\s*Society6.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if s6_name and s6_name.lower() != handle.lower() and "society6" not in s6_name.lower():
                findings.append(Finding(
                    kind="identity", source="marketplace_intel",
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

    # 3. Payhip (real name!)
    try:
        ph_resp = await client.get(
            "https://payhip.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ph_resp.status_code == 200:
            html3 = ph_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ph_name = re.sub(r'\s*[-–]\s*Payhip.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ph_name and ph_name.lower() != handle.lower() and "payhip" not in ph_name.lower():
                findings.append(Finding(
                    kind="identity", source="marketplace_intel",
                    title="Payhip: @" + handle + " → " + ph_name,
                    url="https://payhip.com/" + handle,
                    snippet="Payhip: handle=" + handle + " name=" + ph_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "payhip",
                          "value": handle,
                          "real_name": ph_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="marketplace_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
