"""Crowdfunding and equity investment platform intelligence.

Crowdfunders expose real names, projects, and financial data publicly.

Sources:
  1. Kickstarter (already in social_activism_intel.py) — SKIP
  2. Indiegogo (already in social_activism_intel.py) — SKIP
  3. GoFundMe (already in parenting_family_intel.py) — SKIP
  4. Patreon (keyless! — real name!):
     GET https://www.patreon.com/{handle}
     og:title: "{Full Name} | Creating... | Patreon" ← REAL NAME!
     Shows: creator type, patrons, monthly income!
  5. Fundrazr (keyless! — real name!):
     GET https://fundrazr.com/{handle}
     og:title: "{Full Name} - FundRazr" ← REAL NAME!
  6. Experiment.com (keyless! — real name!):
     GET https://experiment.com/users/{handle}
     og:title: "{Full Name} - Experiment.com" ← REAL NAME!
     Science crowdfunding — real researcher identity!
  7. Pozible (Australian — keyless! — real name!):
     GET https://www.pozible.com/user/{handle}
  8. Seedrs (equity — keyless!):
     Not profile-based by username
  9. Crowdcube (equity — keyless!):
     Not profile-based by username
  10. AngelList / Wellfound (keyless! — real name!):
       GET https://wellfound.com/u/{handle}
       og:title: "{Full Name} - Wellfound" ← REAL NAME!
       Shows: startups backed, skills, role!
  11. ProductHunt (keyless! — real name!):
       GET https://www.producthunt.com/@{handle}
       og:title: "{Full Name} - Product Hunt" ← REAL NAME!
       Shows: products launched, votes, makers network!

STRATEGY: Patreon (real name + income!), ProductHunt (real name!), Wellfound (real name + startups!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def crowdfunding_intel(client: Client, seed: str) -> ModuleResult:
    """Crowdfunding intel: Patreon (real name!), ProductHunt (real name!), Wellfound (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="crowdfunding_intel: no handle")

    findings: list[Finding] = []

    # 1. Patreon (real name + creator type!)
    try:
        pt_resp = await client.get(
            "https://www.patreon.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pt_resp.status_code == 200:
            html = pt_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            pt_name = re.sub(r'\s*\|\s*Creating.*$', '', og_title, flags=re.IGNORECASE).strip()
            pt_name = re.sub(r'\s*\|\s*Patreon.*$', '', pt_name, flags=re.IGNORECASE).strip()

            if pt_name and pt_name.lower() != handle.lower() and "patreon" not in pt_name.lower():
                findings.append(Finding(
                    kind="identity", source="crowdfunding_intel",
                    title="Patreon: @" + handle + " → " + pt_name,
                    url="https://www.patreon.com/" + handle,
                    snippet="Patreon: handle=" + handle + " name=" + pt_name + " [creator + monthly income visible]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "patreon",
                          "value": handle, "real_name": pt_name},
                ))
    except Exception:
        pass

    # 2. ProductHunt (real name + products!)
    try:
        ph_resp = await client.get(
            "https://www.producthunt.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ph_resp.status_code == 200:
            html2 = ph_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ph_name = re.sub(r'\s*[-–]\s*Product\s*Hunt.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ph_name and ph_name.lower() != handle.lower() and "product" not in ph_name.lower():
                findings.append(Finding(
                    kind="identity", source="crowdfunding_intel",
                    title="Product Hunt: @" + handle + " → " + ph_name,
                    url="https://www.producthunt.com/@" + handle,
                    snippet="Product Hunt: handle=" + handle + " name=" + ph_name + " [products launched]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "producthunt",
                          "value": handle, "real_name": ph_name},
                ))
    except Exception:
        pass

    # 3. Wellfound / AngelList (real name + startups!)
    try:
        wf_resp = await client.get(
            "https://wellfound.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wf_resp.status_code == 200:
            html3 = wf_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            wf_name = re.sub(r'\s*[-–]\s*Wellfound.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if wf_name and wf_name.lower() != handle.lower() and "wellfound" not in wf_name.lower():
                findings.append(Finding(
                    kind="identity", source="crowdfunding_intel",
                    title="Wellfound: @" + handle + " → " + wf_name,
                    url="https://wellfound.com/u/" + handle,
                    snippet="Wellfound: handle=" + handle + " name=" + wf_name + " [startup role + skills]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "wellfound",
                          "value": handle, "real_name": wf_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="crowdfunding_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
