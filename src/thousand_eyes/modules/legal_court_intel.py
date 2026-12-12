"""Legal, court records, and attorney directory intelligence.

Attorneys and legal professionals expose real identities through bar directories.

Sources:
  1. Martindale-Hubbell (keyless! — real name!):
     GET https://www.martindale.com/attorney/{handle}
     og:title: "{Full Name} - Martindale-Hubbell" ← REAL NAME!
     Shows: bar number, specialization, education, reviews
  2. FindLaw (keyless! — real name!):
     GET https://lawyers.findlaw.com/{handle}
  3. Justia (keyless! — real name!):
     GET https://www.justia.com/lawyers/attorney/{handle}
     og:title: "{Full Name} - Justia" ← REAL NAME!
     Shows: practice areas, bar admissions, education
  4. Avvo (already in activist_legal_intel.py) — SKIP
  5. Super Lawyers (already in activist_legal_intel.py) — SKIP
  6. Bloomberg Law (keyless!):
     Requires subscription
  7. PACER (federal court records — requires login) — SKIP
  8. CourtListener (keyless! — real name!):
     GET https://www.courtlistener.com/docket/{handle}
  9. Rocketlawyer (keyless!):
     Not profile-based
  10. Law.com (keyless! — real name!):
       GET https://www.law.com/author/{handle}
       og:title: "{Full Name} - Law.com" ← REAL NAME!
       Shows: journalist/contributor
  11. Above the Law (keyless! — real name!):
       GET https://abovethelaw.com/author/{handle}
       og:title: "{Full Name} | Above the Law" ← REAL NAME!
       Shows: legal blog contributor
  12. Lexology (keyless! — real name!):
       GET https://www.lexology.com/contributors/{handle}
       og:title: "{Full Name} - Lexology" ← REAL NAME!
       Shows: firm, practice area, articles

STRATEGY: Justia (real name + bar!), Above the Law (real name!), Law.com (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def legal_court_intel(client: Client, seed: str) -> ModuleResult:
    """Legal intel: Justia (real name + bar!), Above the Law (real name!), Law.com."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="legal_court_intel: no handle")

    findings: list[Finding] = []

    # 1. Justia lawyer (real name + bar + practice areas!)
    try:
        jt_resp = await client.get(
            "https://www.justia.com/lawyers/attorney/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if jt_resp.status_code == 200:
            html = jt_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            jt_name = re.sub(r'\s*[-–]\s*Justia.*$', '', og_title, flags=re.IGNORECASE).strip()

            if jt_name and jt_name.lower() != handle.lower() and "justia" not in jt_name.lower():
                findings.append(Finding(
                    kind="identity", source="legal_court_intel",
                    title="Justia: @" + handle + " → " + jt_name,
                    url="https://www.justia.com/lawyers/attorney/" + handle,
                    snippet="Justia: handle=" + handle + " name=" + jt_name + " [bar + practice areas + education]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "justia",
                          "value": handle, "real_name": jt_name},
                ))
    except Exception:
        pass

    # 2. Above the Law blog (real name!)
    try:
        atl_resp = await client.get(
            "https://abovethelaw.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if atl_resp.status_code == 200:
            html2 = atl_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            atl_name = re.sub(r'\s*\|\s*Above\s*the\s*Law.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if atl_name and atl_name.lower() != handle.lower() and "law" not in atl_name.lower():
                findings.append(Finding(
                    kind="identity", source="legal_court_intel",
                    title="Above the Law: @" + handle + " → " + atl_name,
                    url="https://abovethelaw.com/author/" + handle,
                    snippet="Above the Law: handle=" + handle + " name=" + atl_name + " [legal journalist]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "above_the_law",
                          "value": handle, "real_name": atl_name},
                ))
    except Exception:
        pass

    # 3. Law.com author (real name!)
    try:
        lc_resp = await client.get(
            "https://www.law.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lc_resp.status_code == 200:
            html3 = lc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            lc_name = re.sub(r'\s*[-–]\s*Law\.com.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if lc_name and lc_name.lower() != handle.lower() and "law.com" not in lc_name.lower():
                findings.append(Finding(
                    kind="identity", source="legal_court_intel",
                    title="Law.com: @" + handle + " → " + lc_name,
                    url="https://www.law.com/author/" + handle,
                    snippet="Law.com: handle=" + handle + " name=" + lc_name + " [legal journalist]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "law_com",
                          "value": handle, "real_name": lc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="legal_court_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
