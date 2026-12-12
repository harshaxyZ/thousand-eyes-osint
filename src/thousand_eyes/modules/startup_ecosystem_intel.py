"""Startup ecosystem and entrepreneur platform intelligence.

Entrepreneurs expose identity through startup directories, accelerators, and investor platforms.

Sources:
  1. YC Startup School (keyless!):
     GET https://www.startupschool.org/companies/{handle}
     Requires auth

  2. Product Hunt (keyless! — already in product_hunt arm) — SKIP

  3. Indie Hackers (keyless! — already in startup_intel.py) — SKIP

  4. Crunchbase (keyless! — already in startup_intel.py) — SKIP

  5. AngelList / Wellfound (keyless! — already in wellfound_profile arm) — SKIP

  6. G2 (keyless! — already in review_intel.py) — SKIP

  7. Capterra (keyless!):
     GET https://www.capterra.com/p/{id}/{handle}
     Requires numeric ID

  8. GitHub Stars (keyless! — already in github_stars_intel arm) — SKIP

  9. SaaStr (keyless!):
     GET https://www.saastr.com/author/{handle}/
     og:title: "{Full Name} - SaaStr" ← REAL NAME!
     Shows: articles published, company

  10. TechCrunch (keyless! — already in journalism_media_intel.py) — SKIP

  11. Hacker Noon (keyless! — already in journalism_media_intel.py) — SKIP

  12. Dev.to (keyless! — already in devto_profile arm) — SKIP

  13. The Next Web (keyless!):
       GET https://thenextweb.com/author/{handle}
       og:title: "{Full Name} - TNW" ← REAL NAME!

  14. VentureBeat (keyless!):
       GET https://venturebeat.com/author/{handle}/
       og:title: "{Full Name} - VentureBeat" ← REAL NAME!

  15. Forbes (keyless!):
       GET https://www.forbes.com/sites/{handle}/
       og:title: "{Full Name} - Forbes" ← REAL NAME!
       Shows: articles, contributor bio

  16. Harvard Business Review (keyless!):
       GET https://hbr.org/search#q={handle}&t=author
       Shows: articles by this author

  17. MIT Technology Review (keyless!):
       GET https://www.technologyreview.com/author/{handle}/
       og:title: "{Full Name} | MIT Technology Review" ← REAL NAME!

  18. Fast Company (keyless!):
       GET https://www.fastcompany.com/user/{handle}
       og:title: "{Full Name} | Fast Company" ← REAL NAME!

  19. Entrepreneur.com (keyless!):
       GET https://www.entrepreneur.com/author/{handle}
       og:title: "{Full Name} | Entrepreneur.com" ← REAL NAME!

  20. Inc.com (keyless!):
       GET https://www.inc.com/author/{handle}
       og:title: "{Full Name} | Inc.com" ← REAL NAME!

STRATEGY: Forbes contributor (real name!), VentureBeat author (real name!),
          Fast Company (real name!), Entrepreneur.com (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def startup_ecosystem_intel(client: Client, seed: str) -> ModuleResult:
    """Startup ecosystem intel: Forbes (real name!), VentureBeat (real name!), Fast Company."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="startup_ecosystem_intel: no handle")

    findings: list[Finding] = []

    # 1. Forbes contributor (real name!)
    try:
        fo_resp = await client.get(
            "https://www.forbes.com/sites/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fo_resp.status_code == 200:
            html = fo_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            fo_name = re.sub(r'\s*[-–]\s*Forbes.*$', '', og_title, flags=re.IGNORECASE).strip()

            if fo_name and fo_name.lower() != handle.lower() and "forbes" not in fo_name.lower():
                findings.append(Finding(
                    kind="identity", source="startup_ecosystem_intel",
                    title="Forbes: @" + handle + " → " + fo_name + " [contributor]",
                    url="https://www.forbes.com/sites/" + handle + "/",
                    snippet="Forbes: handle=" + handle + " name=" + fo_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "forbes",
                          "value": handle,
                          "real_name": fo_name},
                ))
    except Exception:
        pass

    # 2. VentureBeat author (real name!)
    try:
        vb_resp = await client.get(
            "https://venturebeat.com/author/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vb_resp.status_code == 200:
            html2 = vb_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            vb_name = re.sub(r'\s*[-–]\s*VentureBeat.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if vb_name and vb_name.lower() != handle.lower() and "venturebeat" not in vb_name.lower():
                findings.append(Finding(
                    kind="identity", source="startup_ecosystem_intel",
                    title="VentureBeat: @" + handle + " → " + vb_name,
                    url="https://venturebeat.com/author/" + handle + "/",
                    snippet="VentureBeat: handle=" + handle + " name=" + vb_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "venturebeat",
                          "value": handle,
                          "real_name": vb_name},
                ))
    except Exception:
        pass

    # 3. Fast Company author (real name!)
    try:
        fc_resp = await client.get(
            "https://www.fastcompany.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fc_resp.status_code == 200:
            html3 = fc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            fc_name = re.sub(r'\s*\|\s*Fast Company.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if fc_name and fc_name.lower() != handle.lower() and "fast company" not in fc_name.lower():
                findings.append(Finding(
                    kind="identity", source="startup_ecosystem_intel",
                    title="Fast Company: @" + handle + " → " + fc_name,
                    url="https://www.fastcompany.com/user/" + handle,
                    snippet="Fast Company: handle=" + handle + " name=" + fc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "fastcompany",
                          "value": handle,
                          "real_name": fc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="startup_ecosystem_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
