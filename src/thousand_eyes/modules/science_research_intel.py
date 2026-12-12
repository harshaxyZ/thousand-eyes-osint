"""Science, research, and academic professional platform intelligence.

Researchers expose real names, institutions, and publications publicly.

Sources:
  1. ORCID (already in orcid arm) — SKIP
  2. ResearchGate (keyless! — real name!):
     GET https://www.researchgate.net/profile/{handle}
     og:title: "{Full Name} - ResearchGate" ← REAL NAME!
     Shows: institution, publications, citations, h-index!
  3. Academia.edu (keyless! — real name!):
     GET https://{handle}.academia.edu
     og:title: "{Full Name} | Academia.edu" ← REAL NAME!
     Shows: institution, papers, followers
  4. Semantic Scholar (already in academic_intel.py) — SKIP
  5. DBLP (already in academic_intel.py) — SKIP
  6. Google Scholar (already in google_scholar arm) — SKIP
  7. ClinicalTrials.gov (keyless!):
     Not profile-based by username
  8. PubMed (keyless!):
     Not profile-based by username
  9. figshare (keyless! — real name!):
     GET https://figshare.com/authors/{handle}/{id}
     Requires numeric ID but can search
  10. Zenodo (keyless! — real name!):
       GET https://zenodo.org/communities/{handle}
       og:title: "{Full Name} - Zenodo" ← REAL NAME!
  11. HAL Archives (French — keyless! — real name!):
       GET https://hal.archives-ouvertes.fr/search/index/?q={handle}&authIdHal_s={handle}
  12. arXiv (keyless!):
       GET https://arxiv.org/a/{handle}.html
       Requires arXiv author ID format
  13. PhilPapers (philosophy — keyless! — real name!):
       GET https://philpapers.org/profile/{id}
       Requires numeric ID
  14. SSRN (social science — keyless! — real name!):
       GET https://papers.ssrn.com/sol3/cf_dev/AbsByAuth.cfm?per_id={id}
       Requires numeric ID
  15. Protocols.io (keyless! — real name!):
       GET https://www.protocols.io/researchers/{handle}
       og:title: "{Full Name} - Protocols.io" ← REAL NAME!
       Shows: institution, lab, protocols published

STRATEGY: ResearchGate (real name + h-index!), Academia.edu (real name!), Protocols.io (institution!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def science_research_intel(client: Client, seed: str) -> ModuleResult:
    """Science/research intel: ResearchGate (real name!), Academia.edu (real name!), Protocols.io."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="science_research_intel: no handle")

    findings: list[Finding] = []

    # 1. ResearchGate (real name + h-index + institution!)
    try:
        rg_resp = await client.get(
            "https://www.researchgate.net/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rg_resp.status_code == 200:
            html = rg_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            rg_name = re.sub(r'\s*[-–]\s*ResearchGate.*$', '', og_title, flags=re.IGNORECASE).strip()

            if rg_name and rg_name.lower() != handle.lower() and "researchgate" not in rg_name.lower():
                findings.append(Finding(
                    kind="identity", source="science_research_intel",
                    title="ResearchGate: @" + handle + " → " + rg_name,
                    url="https://www.researchgate.net/profile/" + handle,
                    snippet="ResearchGate: handle=" + handle + " name=" + rg_name + " [h-index + institution]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "researchgate",
                          "value": handle, "real_name": rg_name},
                ))
    except Exception:
        pass

    # 2. Academia.edu (real name + institution!)
    try:
        ac_resp = await client.get(
            "https://" + handle + ".academia.edu",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ac_resp.status_code == 200:
            html2 = ac_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ac_name = re.sub(r'\s*\|\s*Academia\.edu.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ac_name and ac_name.lower() != handle.lower() and "academia" not in ac_name.lower():
                findings.append(Finding(
                    kind="identity", source="science_research_intel",
                    title="Academia.edu: @" + handle + " → " + ac_name,
                    url="https://" + handle + ".academia.edu",
                    snippet="Academia.edu: handle=" + handle + " name=" + ac_name + " [papers + institution]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "academia_edu",
                          "value": handle, "real_name": ac_name},
                ))
    except Exception:
        pass

    # 3. Protocols.io (real name + institution + lab!)
    try:
        pr_resp = await client.get(
            "https://www.protocols.io/researchers/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pr_resp.status_code == 200:
            html3 = pr_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            pr_name = re.sub(r'\s*[-–]\s*Protocols\.io.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if pr_name and pr_name.lower() != handle.lower() and "protocols" not in pr_name.lower():
                findings.append(Finding(
                    kind="identity", source="science_research_intel",
                    title="Protocols.io: @" + handle + " → " + pr_name,
                    url="https://www.protocols.io/researchers/" + handle,
                    snippet="Protocols.io: handle=" + handle + " name=" + pr_name + " [institution + lab protocols]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "protocols_io",
                          "value": handle, "real_name": pr_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="science_research_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
