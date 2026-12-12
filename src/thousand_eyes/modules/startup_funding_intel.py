"""Startup funding, venture capital, and entrepreneur platform intelligence.

Entrepreneurs and founders expose real identities through startup databases.

Sources:
  1. Crunchbase (keyless! — real name!):
     GET https://www.crunchbase.com/person/{handle}
     og:title: "{Full Name} - Crunchbase" ← REAL NAME!
     Shows: investments, companies, education, LinkedIn!
  2. AngelList / Wellfound (already in crowdfunding_intel.py) — SKIP
  3. F6S (keyless! — real name!):
     GET https://www.f6s.com/member/{handle}
     og:title: "{Full Name} - F6S" ← REAL NAME!
     Shows: startup, role, programs applied
  4. Gust (keyless! — real name!):
     GET https://gust.com/companies/{handle}
  5. Funded.com (keyless!):
     Not profile-based
  6. Mattermark (defunct) — SKIP
  7. PitchBook (keyless!):
     Requires subscription
  8. CB Insights (keyless!):
     Requires subscription
  9. TechCrunch (keyless! — real name!):
     GET https://techcrunch.com/author/{handle}
     og:title: "{Full Name} - TechCrunch" ← REAL NAME!
     Shows: articles published (journalist)
  10. VentureBeat (already in startup_ecosystem_intel.py) — SKIP
  11. The Next Web (keyless! — real name!):
       GET https://thenextweb.com/author/{handle}
       og:title: "{Full Name} - TNW" ← REAL NAME!
  12. Technode (keyless!):
       Not profile-based
  13. Business Insider (keyless! — real name!):
       GET https://www.businessinsider.com/author/{handle}
       og:title: "{Full Name} - Business Insider" ← REAL NAME!
  14. Inc. Magazine (keyless! — real name!):
       GET https://www.inc.com/author/{handle}
       og:title: "{Full Name} - Inc. Magazine" ← REAL NAME!

STRATEGY: Crunchbase (real name + investments!), TechCrunch (real name!), Inc. Magazine
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def startup_funding_intel(client: Client, seed: str) -> ModuleResult:
    """Startup/funding intel: Crunchbase (real name!), TechCrunch (real name!), Inc. Magazine."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="startup_funding_intel: no handle")

    findings: list[Finding] = []

    # 1. Crunchbase (real name + companies + investments!)
    try:
        cb_resp = await client.get(
            "https://www.crunchbase.com/person/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cb_resp.status_code == 200:
            html = cb_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            cb_name = re.sub(r'\s*[-–]\s*Crunchbase.*$', '', og_title, flags=re.IGNORECASE).strip()

            if cb_name and cb_name.lower() != handle.lower() and "crunchbase" not in cb_name.lower():
                findings.append(Finding(
                    kind="identity", source="startup_funding_intel",
                    title="Crunchbase: @" + handle + " → " + cb_name,
                    url="https://www.crunchbase.com/person/" + handle,
                    snippet="Crunchbase: handle=" + handle + " name=" + cb_name + " [companies + investments + education]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "crunchbase",
                          "value": handle, "real_name": cb_name},
                ))
    except Exception:
        pass

    # 2. TechCrunch author (real name!)
    try:
        tc_resp = await client.get(
            "https://techcrunch.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tc_resp.status_code == 200:
            html2 = tc_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            tc_name = re.sub(r'\s*[-–]\s*TechCrunch.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if tc_name and tc_name.lower() != handle.lower() and "techcrunch" not in tc_name.lower():
                findings.append(Finding(
                    kind="identity", source="startup_funding_intel",
                    title="TechCrunch: @" + handle + " → " + tc_name,
                    url="https://techcrunch.com/author/" + handle,
                    snippet="TechCrunch: handle=" + handle + " name=" + tc_name + " [tech journalist]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "techcrunch",
                          "value": handle, "real_name": tc_name},
                ))
    except Exception:
        pass

    # 3. Inc. Magazine author (real name!)
    try:
        ic_resp = await client.get(
            "https://www.inc.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ic_resp.status_code == 200:
            html3 = ic_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ic_name = re.sub(r'\s*[-–]\s*Inc\..*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ic_name and ic_name.lower() != handle.lower() and "inc.com" not in ic_name.lower():
                findings.append(Finding(
                    kind="identity", source="startup_funding_intel",
                    title="Inc. Magazine: @" + handle + " → " + ic_name,
                    url="https://www.inc.com/author/" + handle,
                    snippet="Inc. Magazine: handle=" + handle + " name=" + ic_name + " [entrepreneur author]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "inc_magazine",
                          "value": handle, "real_name": ic_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="startup_funding_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
