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

    # 4. Substack (newsletter creator — real name!)
    try:
        ss_resp = await client.get(
            "https://" + handle + ".substack.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ss_resp.status_code == 200:
            html4 = ss_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            ss_name = re.sub(r'\s*[-–|]\s*Substack.*$', '', og_title4, flags=re.IGNORECASE).strip()
            ss_name = re.sub(r"'s\s+Newsletter.*$", '', ss_name, flags=re.IGNORECASE).strip()

            if ss_name and ss_name.lower() not in {handle.lower(), "substack", ""} and "substack" not in ss_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Substack: @" + handle + " → " + ss_name,
                    url="https://" + handle + ".substack.com",
                    snippet="Substack: handle=" + handle + " name=" + ss_name + " [newsletter creator]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "substack",
                          "value": handle, "real_name": ss_name},
                ))
    except Exception:
        pass

    # 5. Buy Me a Coffee (real name!)
    try:
        bmc_resp = await client.get(
            "https://www.buymeacoffee.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bmc_resp.status_code == 200:
            html5 = bmc_resp.text
            og_title_m5 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html5, re.IGNORECASE)
            og_title5 = og_title_m5.group(1).strip() if og_title_m5 else ""
            # Pattern: "{Full Name} is on Buy Me a Coffee"
            bmc_name_m = re.match(r'^(.+?)\s+is\s+on\s+Buy\s+Me\s+a\s+Coffee', og_title5, re.IGNORECASE)
            if bmc_name_m:
                bmc_name = bmc_name_m.group(1).strip()
            else:
                bmc_name = re.sub(r'\s*[-–|]\s*Buy\s*Me\s*a?\s*Coffee.*$', '', og_title5, flags=re.IGNORECASE).strip()

            if bmc_name and bmc_name.lower() not in {handle.lower(), "buy me a coffee", ""} and "coffee" not in bmc_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Buy Me a Coffee: @" + handle + " → " + bmc_name,
                    url="https://www.buymeacoffee.com/" + handle,
                    snippet="Buy Me a Coffee: handle=" + handle + " name=" + bmc_name + " [creator support]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "buymeacoffee",
                          "value": handle, "real_name": bmc_name},
                ))
    except Exception:
        pass

    # 6. Ko-fi (creator support — real name!)
    try:
        kf_resp = await client.get(
            "https://ko-fi.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if kf_resp.status_code == 200:
            html6 = kf_resp.text
            og_title_m6 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html6, re.IGNORECASE)
            og_title6 = og_title_m6.group(1).strip() if og_title_m6 else ""
            kf_name = re.sub(r'\s*[-–|]\s*Ko-fi.*$', '', og_title6, flags=re.IGNORECASE).strip()
            kf_name = re.sub(r'\s*Support\s*', '', kf_name, flags=re.IGNORECASE).strip()

            if kf_name and kf_name.lower() not in {handle.lower(), "ko-fi", "ko fi", ""} and "ko-fi" not in kf_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Ko-fi: @" + handle + " → " + kf_name,
                    url="https://ko-fi.com/" + handle,
                    snippet="Ko-fi: handle=" + handle + " name=" + kf_name + " [creator support]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "kofi",
                          "value": handle, "real_name": kf_name},
                ))
    except Exception:
        pass

    # 7. Gumroad (digital products — real name!)
    try:
        gm_resp = await client.get(
            "https://" + handle + ".gumroad.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gm_resp.status_code == 200:
            html7 = gm_resp.text
            og_title_m7 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html7, re.IGNORECASE)
            og_title7 = og_title_m7.group(1).strip() if og_title_m7 else ""
            gm_name = re.sub(r'\s*[-–|]\s*Gumroad.*$', '', og_title7, flags=re.IGNORECASE).strip()

            if gm_name and gm_name.lower() not in {handle.lower(), "gumroad", ""} and "gumroad" not in gm_name.lower():
                findings.append(Finding(
                    kind="identity", source="creator_economy_intel",
                    title="Gumroad: @" + handle + " → " + gm_name,
                    url="https://" + handle + ".gumroad.com",
                    snippet="Gumroad: handle=" + handle + " name=" + gm_name + " [digital products store]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "gumroad",
                          "value": handle, "real_name": gm_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="creator_economy_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
