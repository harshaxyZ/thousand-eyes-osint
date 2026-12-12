"""Social activism, crowdfunding, and petition platform intelligence.

Activists, fundraisers, and petition signers expose identity through campaigns.

Sources:
  1. Change.org (keyless!):
     GET https://www.change.org/p/{handle}
     og:title: "{Full Name}'s petition" ← REAL NAME!
     Shows: cause, signatures

     Change.org profile:
     GET https://www.change.org/u/{handle}
     og:title: "{Full Name} - Change.org" ← REAL NAME!
     Shows: petitions started, signed, victories

  2. GoFundMe (keyless!):
     GET https://www.gofundme.com/f/{handle}
     og:title: "Help {Full Name}" or "{Campaign Title}" ← REAL NAME!
     Shows: amount raised, organizer name

  3. Kickstarter (keyless!):
     GET https://www.kickstarter.com/profile/{handle}
     og:title: "{Full Name} - Kickstarter" ← REAL NAME!
     Shows: projects backed/created

  4. Indiegogo (keyless!):
     GET https://www.indiegogo.com/individuals/{handle}
     og:title: "{Full Name} | Indiegogo" ← REAL NAME!
     Shows: campaigns backed/created

  5. Patreon (keyless! — already in volunteer_nonprofit_intel.py) — SKIP

  6. Ko-fi (keyless! — already in volunteer_nonprofit_intel.py) — SKIP

  7. Fundly (keyless!):
     GET https://fundly.com/{handle}
     og:title: "{handle} - Fundly" (not real name usually)

  8. Experiment.com (keyless!):
     GET https://experiment.com/{handle}
     og:title: "{Full Name} | Experiment.com" ← REAL NAME!
     Shows: research campaigns

  9. Causes (keyless!):
     GET https://www.causes.com/{handle}
     og:title: "{Full Name} - Causes" ← REAL NAME!
     Shows: causes supported

  10. MightyCause (keyless!):
       GET https://mightycause.com/{handle}
       og:title: "{Full Name} - MightyCause" ← REAL NAME!

  11. CrowdRise (keyless!):
       GET https://www.crowdrise.com/{handle}
       og:title: "{Full Name} - CrowdRise" ← REAL NAME!

  12. Chuffed (keyless!):
       GET https://chuffed.org/project/{handle}
       og:title: "{Full Name}'s project - Chuffed" ← REAL NAME!

  13. Fundrazr (keyless!):
       GET https://fundrazr.com/{handle}
       og:title: "{handle}'s fundraiser - Fundrazr" (not real name usually)

STRATEGY: Kickstarter (real name!), Indiegogo (real name!), Change.org profile (real name!),
          GoFundMe organizer (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def social_activism_intel(client: Client, seed: str) -> ModuleResult:
    """Social activism/crowdfunding intel: Kickstarter (real name!), Indiegogo, Change.org."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="social_activism_intel: no handle")

    findings: list[Finding] = []

    # 1. Kickstarter profile (real name!)
    try:
        ks_resp = await client.get(
            "https://www.kickstarter.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ks_resp.status_code == 200:
            html = ks_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ks_name = re.sub(r'\s*[-–]\s*Kickstarter.*$', '', og_title, flags=re.IGNORECASE).strip()

            if ks_name and ks_name.lower() != handle.lower() and "kickstarter" not in ks_name.lower():
                findings.append(Finding(
                    kind="identity", source="social_activism_intel",
                    title="Kickstarter: @" + handle + " → " + ks_name,
                    url="https://www.kickstarter.com/profile/" + handle,
                    snippet="Kickstarter: handle=" + handle + " name=" + ks_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "kickstarter",
                          "value": handle,
                          "real_name": ks_name},
                ))
    except Exception:
        pass

    # 2. Indiegogo (real name!)
    try:
        ig_resp = await client.get(
            "https://www.indiegogo.com/individuals/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ig_resp.status_code == 200:
            html2 = ig_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ig_name = re.sub(r'\s*\|\s*Indiegogo.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ig_name and ig_name.lower() != handle.lower() and "indiegogo" not in ig_name.lower():
                findings.append(Finding(
                    kind="identity", source="social_activism_intel",
                    title="Indiegogo: @" + handle + " → " + ig_name,
                    url="https://www.indiegogo.com/individuals/" + handle,
                    snippet="Indiegogo: handle=" + handle + " name=" + ig_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "indiegogo",
                          "value": handle,
                          "real_name": ig_name},
                ))
    except Exception:
        pass

    # 3. Change.org user profile (real name!)
    try:
        co_resp = await client.get(
            "https://www.change.org/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if co_resp.status_code == 200:
            html3 = co_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            co_name = re.sub(r'\s*[-–]\s*Change\.org.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if co_name and co_name.lower() != handle.lower() and "change" not in co_name.lower():
                findings.append(Finding(
                    kind="identity", source="social_activism_intel",
                    title="Change.org: @" + handle + " → " + co_name,
                    url="https://www.change.org/u/" + handle,
                    snippet="Change.org: handle=" + handle + " name=" + co_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "change.org",
                          "value": handle,
                          "real_name": co_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="social_activism_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
