"""Creator economy and fan support platform intelligence.

Content creators expose real identity through fan support and creator platforms.

Sources:
  1. Fanbox (Pixiv fan support — keyless!):
     GET https://{handle}.fanbox.cc
     og:title: "{Full Name} - Fanbox" ← REAL NAME!

  2. Fantia (Japan creator — keyless!):
     GET https://fantia.jp/fanclubs/{id}
     Requires numeric ID

  3. VGen (commission platform — keyless!):
     GET https://vgen.co/{handle}
     og:title: "{Full Name} - VGen" ← REAL NAME!
     Shows: commissions open, art style

  4. Ko-fi (already in volunteer_nonprofit_intel.py) — SKIP

  5. Buy Me a Coffee (already in volunteer_nonprofit_intel.py) — SKIP

  6. Patreon (already in volunteer_nonprofit_intel.py) — SKIP

  7. Throne (wishlist — already in livestream_intel.py) — SKIP

  8. Boosty (Russian Patreon — keyless!):
     GET https://boosty.to/{handle}
     og:title: "{Full Name} | Boosty" ← REAL NAME!

  9. Subscribestar (keyless!):
     GET https://www.subscribestar.com/{handle}
     og:title: "{handle} SubscribeStar subscription page" (not real name usually)

  10. DonationAlerts (keyless!):
       GET https://www.donationalerts.com/r/{handle}
       og:title: "{handle} - DonationAlerts" (not real name usually)

  11. Mango (creator tools — keyless!):
       GET https://mango.so/{handle}
       og:title: "{Full Name} - Mango" ← REAL NAME!

  12. FanjoyX (keyless!):
       GET https://www.fanjoy.co/{handle}
       og:title: "{Full Name}'s Store - Fanjoy" ← REAL NAME!

  13. Fourthwall (keyless!):
       GET https://{handle}.fourthwall.com
       og:title: "{Full Name}'s Store - Fourthwall" ← REAL NAME!

  14. Spring / Spreadshirt (keyless!):
       GET https://www.bonfire.com/store/{handle}/
       og:title: "{Full Name}'s Store - Bonfire" ← REAL NAME!

  15. Teespring/Spring (keyless!):
       GET https://www.teepublic.com/stores/{handle}
       og:title: "{handle}'s Store - TeePublic" (not real name usually)

STRATEGY: VGen commissions (real name!), Boosty.to (real name!), Fanbox (real name!),
          Fourthwall (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def creator_economy_intel(client: Client, seed: str) -> ModuleResult:
    """Creator economy intel: VGen (real name!), Boosty (real name!), Fourthwall (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="creator_economy_intel: no handle")

    findings: list[Finding] = []

    # 1. VGen commissions (real name!)
    try:
        vg_resp = await client.get(
            "https://vgen.co/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vg_resp.status_code == 200:
            html = vg_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            vg_name = re.sub(r'\s*[-–]\s*VGen.*$', '', og_title, flags=re.IGNORECASE).strip()

            if vg_name and vg_name.lower() != handle.lower() and "vgen" not in vg_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="VGen: @" + handle + " → " + vg_name,
                    url="https://vgen.co/" + handle,
                    snippet="VGen: handle=" + handle + " name=" + vg_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "vgen",
                          "value": handle, "real_name": vg_name},
                ))
    except Exception:
        pass

    # 2. Boosty.to (Russian creator platform — real name!)
    try:
        bo_resp = await client.get(
            "https://boosty.to/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bo_resp.status_code == 200:
            html2 = bo_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            bo_name = re.sub(r'\s*\|\s*Boosty.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if bo_name and bo_name.lower() != handle.lower() and "boosty" not in bo_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Boosty: @" + handle + " → " + bo_name,
                    url="https://boosty.to/" + handle,
                    snippet="Boosty: handle=" + handle + " name=" + bo_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "boosty",
                          "value": handle, "real_name": bo_name},
                ))
    except Exception:
        pass

    # 3. Fourthwall creator store (real name!)
    try:
        fw_resp = await client.get(
            "https://" + handle + ".fourthwall.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fw_resp.status_code == 200:
            html3 = fw_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            fw_name = re.sub(r"'s Store\s*[-–]\s*Fourthwall.*$", '', og_title3, flags=re.IGNORECASE).strip()
            fw_name = re.sub(r'\s*[-–]\s*Fourthwall.*$', '', fw_name, flags=re.IGNORECASE).strip()

            if fw_name and fw_name.lower() != handle.lower() and "fourthwall" not in fw_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Fourthwall: @" + handle + " → " + fw_name,
                    url="https://" + handle + ".fourthwall.com",
                    snippet="Fourthwall: handle=" + handle + " name=" + fw_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "fourthwall",
                          "value": handle, "real_name": fw_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="creator_economy_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
