"""Startup and business intelligence — AngelList, Crunchbase, LinkedIn company.

Startup founders and employees leave rich public traces.

Sources:
  1. Wellfound (AngelList Talent — keyless!):
     Already in financial_intel.py as wellfound

  2. Crunchbase (keyless! via public profile):
     GET https://www.crunchbase.com/person/{handle}
     og:title: "{Full Name} - Crunchbase" ← REAL NAME!
     og:description: has role, company, location!

  3. F6S (startup founders — keyless!):
     GET https://www.f6s.com/{handle}
     og:title: "{Full Name} - F6S" ← REAL NAME!
     Startup founder profiles with company + role

  4. CoFoundersLab (keyless!):
     Requires login — SKIP

  5. StartupNation (keyless!):
     Not easily searchable by handle

  6. Indie Hackers (keyless!):
     GET https://www.indiehackers.com/{handle}
     og:title: "{Full Name} | Indie Hackers" ← REAL NAME!
     Shows: MRR, products built!

  7. PitchBook (premium) — SKIP

  8. VC4A (Africa VC network — keyless!):
     GET https://vc4a.com/ventures/{handle}/

  9. Mattermark (acquired, dead) — SKIP

  10. Notion pages (public — indexed):
       Personal Notion pages sometimes have contact info

  11. Product Hunt (keyless! — already in social_sharing_intel.py):
       Already covered

  12. BetaList (pre-launch startups — keyless!):
       GET https://betalist.com/startups/{slug}
       Founder info

  13. Hacker News "Who is Hiring" posts (keyless!):
       Search via HNAPI for handle in job posts

  14. Angel.co company profiles (keyless!):
       GET https://angel.co/{handle}
       og:title: "{Full Name} | Wellfound" ← REAL NAME!

  15. Gust (startup investor platform — keyless!):
       GET https://gust.com/companies/{slug}
       Founder profiles

STRATEGY: Crunchbase (name + role + company!), F6S (name + startup!), Indie Hackers (name + MRR!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def startup_intel(client: Client, seed: str) -> ModuleResult:
    """Startup intel: Crunchbase (name + role!), F6S (name + startup!), Indie Hackers (name + MRR!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="startup_intel: no handle")

    findings: list[Finding] = []

    # 1. Crunchbase person profile (real name + role + company!)
    try:
        cb_resp = await client.get(
            "https://www.crunchbase.com/person/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cb_resp.status_code == 200:
            html = cb_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            cb_name = re.sub(r'\s*[-–]\s*Crunchbase.*$', '', og_title, flags=re.IGNORECASE).strip()

            if cb_name and cb_name.lower() != handle.lower() and "crunchbase" not in cb_name.lower():
                findings.append(Finding(
                    kind="identity", source="startup_intel",
                    title="Crunchbase: " + cb_name,
                    url="https://www.crunchbase.com/person/" + handle,
                    snippet="Crunchbase: handle=" + handle
                            + " name=" + cb_name
                            + (" desc=" + og_desc[:50] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "crunchbase",
                          "value": handle,
                          "real_name": cb_name},
                ))
    except Exception:
        pass

    # 2. Indie Hackers (real name + products + MRR!)
    try:
        ih_resp = await client.get(
            "https://www.indiehackers.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ih_resp.status_code == 200:
            html2 = ih_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            og_desc2 = og_desc_m2.group(1).strip() if og_desc_m2 else ""
            ih_name = re.sub(r'\s*\|\s*Indie Hackers.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ih_name and ih_name.lower() != handle.lower() and "indie" not in ih_name.lower():
                findings.append(Finding(
                    kind="identity", source="startup_intel",
                    title="Indie Hackers: @" + handle + " → " + ih_name,
                    url="https://www.indiehackers.com/" + handle,
                    snippet="IH: handle=" + handle
                            + " name=" + ih_name
                            + (" desc=" + og_desc2[:50] if og_desc2 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "indiehackers",
                          "value": handle,
                          "real_name": ih_name},
                ))
    except Exception:
        pass

    # 3. F6S (startup founder profiles — real name!)
    try:
        f6s_resp = await client.get(
            "https://www.f6s.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if f6s_resp.status_code == 200:
            html3 = f6s_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            f6s_name = re.sub(r'\s*[-–]\s*F6S.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if f6s_name and f6s_name.lower() != handle.lower() and "f6s" not in f6s_name.lower():
                findings.append(Finding(
                    kind="identity", source="startup_intel",
                    title="F6S: @" + handle + " → " + f6s_name,
                    url="https://www.f6s.com/" + handle,
                    snippet="F6S: handle=" + handle + " name=" + f6s_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "f6s",
                          "value": handle,
                          "real_name": f6s_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="startup_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
