"""Portfolio and creative showcase platform intelligence.

Portfolio platforms universally use real names for professional credibility.

Sources:
  1. Behance (Adobe — keyless!):
     GET https://www.behance.net/{handle}
     og:title: "{Full Name} on Behance" ← REAL NAME!
     og:description: has location, profession, follower count!

     Behance API v2 (keyless!):
     GET https://www.behance.net/v2/users/{handle}?client_id=...
     Requires client_id — SKIP public endpoint

  2. Dribbble (keyless!):
     GET https://dribbble.com/{handle}
     og:title: "{Full Name} - Dribbble" ← REAL NAME!
     og:description: has location + profession

  3. Cargo (portfolio — keyless!):
     GET https://cargo.site/{handle}

  4. Format (portfolio — keyless!):
     GET https://{handle}.format.com
     Custom domains make scraping harder

  5. Squarespace portfolio (custom domains) — SKIP

  6. Wix portfolio (custom domains) — SKIP

  7. Adobe Portfolio (keyless!):
     GET https://{handle}.myportfolio.com
     og:title: "{Full Name}" ← REAL NAME!

  8. Carbonmade (keyless!):
     GET https://{handle}.carbonmade.com
     og:title: "{Full Name} - Portfolio"

  9. Journo Portfolio (journalists — keyless!):
     GET https://www.journoportfolio.com/users/{handle}/
     og:title: "{Full Name} - Journo Portfolio" ← REAL NAME + journalist!

  10. Muck Rack (journalists — keyless!):
       GET https://muckrack.com/{handle}
       og:title: "{Full Name} - Muck Rack" ← REAL NAME!
       Also: beats, publications, article count!

  11. Contently (journalists/content creators — keyless!):
       GET https://contently.com/portfolios/{handle}
       og:title: "{Full Name}" ← REAL NAME!

  12. Clippings.me (journalists — keyless!):
       GET https://www.clippings.me/{handle}
       og:title: "{Full Name}" ← REAL NAME!

  13. Authory (writers — keyless!):
       GET https://authory.com/{handle}
       og:title: "{Full Name} - Authory" ← REAL NAME!

STRATEGY: Behance (real name!), Dribbble (real name!), Muck Rack (name + journalist intel!), Journo Portfolio
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def portfolio_intel(client: Client, seed: str) -> ModuleResult:
    """Portfolio intel: Behance (real name!), Dribbble (real name!), Muck Rack (journalist intel!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="portfolio_intel: no handle")

    findings: list[Finding] = []

    # 1. Behance (Adobe — real name!)
    try:
        bh_resp = await client.get(
            "https://www.behance.net/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bh_resp.status_code == 200:
            html = bh_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            bh_name = re.sub(r'\s+on\s+Behance.*$', '', og_title, flags=re.IGNORECASE).strip()

            if bh_name and bh_name.lower() != handle.lower() and "behance" not in bh_name.lower():
                findings.append(Finding(
                    kind="identity", source="portfolio_intel",
                    title="Behance: @" + handle + " → " + bh_name,
                    url="https://www.behance.net/" + handle,
                    snippet="Behance: handle=" + handle
                            + " name=" + bh_name
                            + (" desc=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "behance",
                          "value": handle,
                          "real_name": bh_name},
                ))
    except Exception:
        pass

    # 2. Dribbble (real name!)
    try:
        db_resp = await client.get(
            "https://dribbble.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if db_resp.status_code == 200:
            html2 = db_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            og_desc2 = og_desc_m2.group(1).strip() if og_desc_m2 else ""
            db_name = re.sub(r'\s*[-–]\s*Dribbble.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if db_name and db_name.lower() != handle.lower() and "dribbble" not in db_name.lower():
                findings.append(Finding(
                    kind="identity", source="portfolio_intel",
                    title="Dribbble: @" + handle + " → " + db_name,
                    url="https://dribbble.com/" + handle,
                    snippet="Dribbble: handle=" + handle
                            + " name=" + db_name
                            + (" desc=" + og_desc2[:40] if og_desc2 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "dribbble",
                          "value": handle,
                          "real_name": db_name},
                ))
    except Exception:
        pass

    # 3. Muck Rack (journalist platform — real name + beats!)
    try:
        mr_resp = await client.get(
            "https://muckrack.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mr_resp.status_code == 200:
            html3 = mr_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            og_desc3 = og_desc_m3.group(1).strip() if og_desc_m3 else ""
            mr_name = re.sub(r'\s*[-–]\s*Muck Rack.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if mr_name and mr_name.lower() != handle.lower() and "muck" not in mr_name.lower():
                findings.append(Finding(
                    kind="identity", source="portfolio_intel",
                    title="Muck Rack: @" + handle + " → " + mr_name + " [journalist]",
                    url="https://muckrack.com/" + handle,
                    snippet="MuckRack: handle=" + handle
                            + " name=" + mr_name
                            + (" desc=" + og_desc3[:50] if og_desc3 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "muckrack",
                          "value": handle,
                          "real_name": mr_name,
                          "profession": "journalist"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="portfolio_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
