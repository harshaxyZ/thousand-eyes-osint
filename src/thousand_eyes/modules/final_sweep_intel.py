"""Final sweep intelligence module — covers remaining niche platforms.

Sources:
  1. Flipboard (keyless! — real name!):
     GET https://flipboard.com/@{handle}
     og:title: "{Full Name} - Flipboard" ← REAL NAME!
     Shows: news magazines, topic curation
  2. Scoop.it (keyless! — real name!):
     GET https://www.scoop.it/u/{handle}
     og:title: "{Full Name} - Scoop.it" ← REAL NAME!
     Shows: topic curation, followers
  3. Paper.li (keyless! — real name!):
     GET https://paper.li/{handle}
     og:title: "{Full Name}'s Paper - Paper.li" ← REAL NAME!
     Shows: news paper, sources
  4. Flippa (keyless! — real name!):
     GET https://flippa.com/users/{handle}
     og:title: "{Full Name} - Flippa" ← REAL NAME!
     Shows: website buyer/seller, transactions
  5. Empire Flippers (keyless! — real name!):
     GET https://empireflippers.com/author/{handle}
     og:title: "{Full Name} - Empire Flippers" ← REAL NAME!
  6. Microacquire (keyless! — real name!):
     GET https://app.microacquire.com/profiles/{handle}
     og:title: "{Full Name} - MicroAcquire" ← REAL NAME!
     Shows: startup buyer/seller profile

STRATEGY: Flipboard (real name!), Flippa (real name!), Scoop.it (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def final_sweep_intel(client: Client, seed: str) -> ModuleResult:
    """Final sweep: Flipboard (real name!), Flippa (real name!), Scoop.it (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="final_sweep_intel: no handle")

    findings: list[Finding] = []

    # 1. Flipboard (real name + topic magazines!)
    try:
        fb_resp = await client.get(
            "https://flipboard.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fb_resp.status_code == 200:
            html = fb_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            fb_name = re.sub(r'\s*[-–]\s*Flipboard.*$', '', og_title, flags=re.IGNORECASE).strip()

            if fb_name and fb_name.lower() != handle.lower() and "flipboard" not in fb_name.lower():
                findings.append(Finding(
                    kind="identity", source="final_sweep_intel",
                    title="Flipboard: @" + handle + " → " + fb_name,
                    url="https://flipboard.com/@" + handle,
                    snippet="Flipboard: handle=" + handle + " name=" + fb_name + " [news magazines + topics]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "flipboard",
                          "value": handle, "real_name": fb_name},
                ))
    except Exception:
        pass

    # 2. Flippa (website buyer/seller — real name!)
    try:
        fp_resp = await client.get(
            "https://flippa.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fp_resp.status_code == 200:
            html2 = fp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            fp_name = re.sub(r'\s*[-–]\s*Flippa.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if fp_name and fp_name.lower() != handle.lower() and "flippa" not in fp_name.lower():
                findings.append(Finding(
                    kind="identity", source="final_sweep_intel",
                    title="Flippa: @" + handle + " → " + fp_name,
                    url="https://flippa.com/users/" + handle,
                    snippet="Flippa: handle=" + handle + " name=" + fp_name + " [website buyer/seller]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "flippa",
                          "value": handle, "real_name": fp_name},
                ))
    except Exception:
        pass

    # 3. Scoop.it (real name + content curations!)
    try:
        sc_resp = await client.get(
            "https://www.scoop.it/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sc_resp.status_code == 200:
            html3 = sc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            sc_name = re.sub(r'\s*[-–]\s*Scoop\.it.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if sc_name and sc_name.lower() != handle.lower() and "scoop" not in sc_name.lower():
                findings.append(Finding(
                    kind="identity", source="final_sweep_intel",
                    title="Scoop.it: @" + handle + " → " + sc_name,
                    url="https://www.scoop.it/u/" + handle,
                    snippet="Scoop.it: handle=" + handle + " name=" + sc_name + " [content curation + topics]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "scoop_it",
                          "value": handle, "real_name": sc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="final_sweep_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
