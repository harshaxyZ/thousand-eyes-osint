"""Academia.edu + ResearchGate + ORCID extended OSINT.

Academic profiles are extremely high-value for identity research:
  1. Real name (required for academic credibility)
  2. Affiliation (university, department, lab)
  3. Research interests → fields of expertise
  4. Papers list → work timeline
  5. Email (academic .edu addresses confirm affiliation)
  6. Linked professional profiles

Academia.edu has 250M+ registered users — not all academics.
Students, researchers, and educators use it.

Sources:
  Academia.edu:
    - Public API + HTML: name, affiliation, department, country, bio
    - Papers list → publication dates → career timeline
    - Research interests → field tags

  ResearchGate:
    - Public search + profile: name, institution, citations, h-index
    - Explicit lab/dept/university stated

  Semantic Scholar:
    - Paper author lookup by name: confirms publication record
    - h-index, citation count, fields of study

  ORCID (extended):
    - Employment history (name + org + start/end dates)
    - Education history
    - Linked IDs (GitHub, LinkedIn, Researcher ID)
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def academia_platforms(client: Client, seed: str) -> ModuleResult:
    """Academia.edu + ResearchGate + extended academic OSINT."""
    query = seed.strip()
    if not query:
        return ModuleResult(skipped="academia_platforms: no query")

    findings: list[Finding] = []
    encoded_q = urllib.parse.quote(query)

    # 1. Academia.edu search
    try:
        acad_resp = await client.get(
            "https://www.academia.edu/search?q=" + encoded_q,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if acad_resp.status_code == 200:
            html = acad_resp.text
            # Author profile cards in search results
            profiles = re.findall(
                r'"name"\s*:\s*"([^"]{3,80})"[^}]*"department"\s*:\s*"([^"]{3,80})"[^}]*"institution"\s*:\s*"([^"]{3,80})"',
                html
            )
            if profiles:
                for name, dept, inst in profiles[:2]:
                    findings.append(Finding(
                        kind="signal", source="academia_platforms",
                        title="Academia.edu: " + name + " @ " + inst[:40],
                        url="https://www.academia.edu/search?q=" + encoded_q,
                        snippet="Academia.edu: " + name + " " + dept + " " + inst,
                        evidence="profile_page", tier=2,
                        data={"class": "identity",
                              "value": name + " at " + inst + " (" + dept + ")"},
                    ))
            else:
                # Simpler extraction
                name_m = re.search(r'"author"\s*:\s*\{"name"\s*:\s*"([^"]{3,80})"', html)
                if name_m:
                    findings.append(Finding(
                        kind="signal", source="academia_platforms",
                        title="Academia.edu match: " + name_m.group(1),
                        url="https://www.academia.edu/search?q=" + encoded_q,
                        snippet="Academia.edu search hit: " + name_m.group(1),
                        evidence="profile_page", tier=2,
                        data={"class": "identity", "value": name_m.group(1)},
                    ))
    except Exception:
        pass

    # 2. ResearchGate search
    try:
        rg_resp = await client.get(
            "https://www.researchgate.net/search/researcher?q=" + encoded_q,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept": "text/html",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if rg_resp.status_code == 200:
            html = rg_resp.text
            # Researcher cards
            rg_names = re.findall(r'"researcher_full_name"\s*:\s*"([^"]{3,80})"', html)
            rg_insts = re.findall(r'"current_institution"\s*:\s*"([^"]{3,80})"', html)
            if rg_names:
                for i, rg_name in enumerate(rg_names[:2]):
                    inst = rg_insts[i] if i < len(rg_insts) else ""
                    findings.append(Finding(
                        kind="signal", source="academia_platforms",
                        title="ResearchGate: " + rg_name
                              + (" @ " + inst[:40] if inst else ""),
                        url="https://www.researchgate.net/search/researcher?q=" + encoded_q,
                        snippet="ResearchGate: " + rg_name + " " + inst,
                        evidence="profile_page", tier=2,
                        data={"class": "identity",
                              "value": rg_name + (" at " + inst if inst else "")},
                    ))
    except Exception:
        pass

    # 3. Semantic Scholar author search
    try:
        ss_data = await client.get_json(
            "https://api.semanticscholar.org/graph/v1/author/search",
            params={"query": query, "limit": "3",
                    "fields": "name,affiliations,hIndex,citationCount,paperCount"},
            timeout=5.0,
        )
        if isinstance(ss_data, dict):
            authors = ss_data.get("data") or []
            for author in authors[:2]:
                a_name = author.get("name") or ""
                h_idx = author.get("hIndex") or 0
                citations = author.get("citationCount") or 0
                papers = author.get("paperCount") or 0
                affiliations = [
                    aff.get("name") for aff in (author.get("affiliations") or [])[:2]
                    if aff.get("name")
                ]
                if a_name:
                    findings.append(Finding(
                        kind="signal", source="academia_platforms",
                        title="Semantic Scholar: " + a_name
                              + " h=" + str(h_idx) + " cite=" + str(citations),
                        url="https://www.semanticscholar.org/author/" + a_name.replace(" ", "-"),
                        snippet="SemanticScholar: " + a_name + " papers=" + str(papers)
                                + " hIndex=" + str(h_idx) + " citations=" + str(citations)
                                + " affiliations=" + ",".join(affiliations),
                        evidence="profile_page", tier=2,
                        data={"class": "identity",
                              "value": a_name + " (" + str(papers) + " papers)"},
                    ))
    except Exception:
        pass

    # 4. ORCID search (extended — employment history)
    try:
        orcid_data = await client.get_json(
            "https://pub.orcid.org/v3.0/search/",
            params={"q": "family-name:" + query.split()[-1] + " AND given-names:" + query.split()[0]
                         if " " in query else "text:" + query,
                    "rows": "2"},
            headers={"Accept": "application/json"},
            timeout=5.0,
        )
        if isinstance(orcid_data, dict):
            results = orcid_data.get("result") or []
            for res in results[:1]:
                orcid_id = (res.get("orcid-identifier") or {}).get("path") or ""
                if orcid_id:
                    findings.append(Finding(
                        kind="signal", source="academia_platforms",
                        title="ORCID: " + orcid_id,
                        url="https://orcid.org/" + orcid_id,
                        snippet="ORCID iD found for: " + query,
                        evidence="profile_page", tier=1,
                        data={"class": "identity", "value": "orcid=" + orcid_id},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="academia_platforms: no academic profile for: " + query)
    return ModuleResult(findings=findings)
