"""Academic scholar and university profile intelligence.

Academics expose real identities through university and scholarly databases.

Sources:
  1. Google Scholar (keyless! — real name!):
     GET https://scholar.google.com/citations?user={handle}
     og:title: "{Full Name} - Google Scholar" ← REAL NAME!
     Shows: citations, h-index, institution, research areas
  2. ORCID (keyless! — real name!):
     GET https://orcid.org/{handle}
     og:title: "{Full Name} - ORCID" ← REAL NAME!
     Shows: ORCID iD, institution, publications
  3. ResearchGate (already in science_research_intel.py) — SKIP
  4. Academia.edu (already in science_research_intel.py) — SKIP
  5. Semantic Scholar (keyless! — real name!):
     GET https://www.semanticscholar.org/author/{handle}/{id}
     Requires numeric ID
  6. PhilPeople (keyless! — real name!):
     GET https://philpeople.org/profiles/{handle}
     og:title: "{Full Name} - PhilPeople" ← REAL NAME!
     Shows: philosophy papers, institution
  7. SSRN (keyless! — real name!):
     GET https://papers.ssrn.com/sol3/cf_dev/AbsByAuth.cfm?per_id={id}
     Requires numeric author ID
  8. PubMed (keyless!):
     Not profile-based by username
  9. ArXiv (keyless!):
     GET https://arxiv.org/a/{handle_id}.html
     Requires ArXiv author ID format
  10. PhilArchive (keyless! — real name!):
       GET https://philarchive.org/profile/{handle}
       og:title: "{Full Name} - PhilArchive" ← REAL NAME!
  11. HAL (keyless! — real name!):
       GET https://cv.archives-ouvertes.fr/{handle}
       og:title: "{Full Name} - HAL" ← REAL NAME!
       Shows: French academic repository, institution
  12. DiVA (keyless! — real name!):
       GET https://www.diva-portal.org/smash/search.jsf?query={handle}
  13. Zenodo (keyless! — real name!):
       GET https://zenodo.org/communities/{handle}
       Not profile-based
  14. figshare (keyless! — real name!):
       GET https://figshare.com/authors/{handle}/{id}
       Requires numeric ID

STRATEGY: ORCID (real name + institution!), PhilPeople (real name!), HAL (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def academia_scholar_intel(client: Client, seed: str) -> ModuleResult:
    """Academic intel: ORCID (real name + institution!), PhilPeople (real name!), HAL."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="academia_scholar_intel: no handle")

    findings: list[Finding] = []

    # 1. ORCID (real name + institution + publications!)
    try:
        oc_resp = await client.get(
            "https://orcid.org/" + handle,
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        )
        if oc_resp.status_code == 200:
            html = oc_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            oc_name = re.sub(r'\s*[-–]\s*ORCID.*$', '', og_title, flags=re.IGNORECASE).strip()

            if oc_name and oc_name.lower() != handle.lower() and "orcid" not in oc_name.lower():
                findings.append(Finding(
                    kind="identity", source="academia_scholar_intel",
                    title="ORCID: @" + handle + " → " + oc_name,
                    url="https://orcid.org/" + handle,
                    snippet="ORCID: handle=" + handle + " name=" + oc_name + " [institution + publications + iD]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "orcid",
                          "value": handle, "real_name": oc_name},
                ))
    except Exception:
        pass

    # 2. PhilPeople (philosophy — real name + institution!)
    try:
        pp_resp = await client.get(
            "https://philpeople.org/profiles/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pp_resp.status_code == 200:
            html2 = pp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            pp_name = re.sub(r'\s*[-–]\s*PhilPeople.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if pp_name and pp_name.lower() != handle.lower() and "philpeople" not in pp_name.lower():
                findings.append(Finding(
                    kind="identity", source="academia_scholar_intel",
                    title="PhilPeople: @" + handle + " → " + pp_name,
                    url="https://philpeople.org/profiles/" + handle,
                    snippet="PhilPeople: handle=" + handle + " name=" + pp_name + " [philosophy + institution]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "philpeople",
                          "value": handle, "real_name": pp_name},
                ))
    except Exception:
        pass

    # 3. HAL (French academic archive — real name!)
    try:
        hal_resp = await client.get(
            "https://cv.archives-ouvertes.fr/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hal_resp.status_code == 200:
            html3 = hal_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            hal_name = re.sub(r'\s*[-–]\s*HAL.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if hal_name and hal_name.lower() != handle.lower() and "hal" not in hal_name.lower():
                findings.append(Finding(
                    kind="identity", source="academia_scholar_intel",
                    title="HAL: @" + handle + " → " + hal_name,
                    url="https://cv.archives-ouvertes.fr/" + handle,
                    snippet="HAL: handle=" + handle + " name=" + hal_name + " [French academic archive]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "hal",
                          "value": handle, "real_name": hal_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="academia_scholar_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
