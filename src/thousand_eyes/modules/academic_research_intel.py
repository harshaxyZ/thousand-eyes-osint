"""Academic research OSINT — Scholar, Semantic Scholar, ORCID, OpenAlex.

HIGH SIGNAL for academics and researchers.

Sources:
  - Google Scholar: citations, h-index, institution, interests
  - Semantic Scholar API: affiliation, paper count, citation count (keyless)
  - ORCID registry: ORCID ID, institution, employment, works
  - OpenAlex API: author works count, cited-by count, institution

No API key required for any of these.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def academic_research_intel(client: Client, seed: str) -> ModuleResult:
    """Google Scholar, Semantic Scholar, ORCID, OpenAlex: academic identity."""
    is_email = "@" in seed
    handle = (seed.split("@")[0] if is_email else seed).strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="academic_research_intel: no handle")

    findings: list[Finding] = []

    # 1. Google Scholar — user={handle} is a Scholar user ID
    try:
        scholar_resp = await client.get(
            f"https://scholar.google.com/citations",
            params={"hl": "en", "user": handle},
            headers={"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)"},
        )
        if scholar_resp.status_code == 200:
            html = scholar_resp.text
            # Scholar page title: "Name - Google Scholar"
            m = re.search(r'<meta[^>]+name="?og:title"?[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if not m:
                m = re.search(r'<title>([^<]+)</title>', html, re.IGNORECASE)
            if m:
                title_text = m.group(1).strip()
                name = re.sub(r'\s*[-–]\s*Google Scholar.*$', '', title_text, flags=re.IGNORECASE).strip()
                if name and name.lower() not in (handle.lower(), "google scholar", "citations"):
                    findings.append(Finding(
                        kind="identity", source="academic_research_intel",
                        title=f"Google Scholar: {name}",
                        url=f"https://scholar.google.com/citations?user={handle}",
                        snippet=f"Google Scholar profile: {name}",
                        evidence="body_named", tier=1,
                        data={"class": "name", "value": name, "platform": "google_scholar"},
                    ))

            # Citation count
            cite_match = re.search(r'Citations.*?(\d[\d,]+)', html[:8000], re.IGNORECASE | re.DOTALL)
            if cite_match:
                cite_count = cite_match.group(1).replace(",", "")
                findings.append(Finding(
                    kind="signal", source="academic_research_intel",
                    title=f"Google Scholar citations: {cite_count}",
                    url=f"https://scholar.google.com/citations?user={handle}",
                    snippet=f"Total citations: {cite_count}",
                    evidence="handle_only", tier=2,
                    data={"class": "metric", "value": f"citations={cite_count}", "platform": "google_scholar"},
                ))

            # Affiliation
            aff_match = re.search(r'<div[^>]+class="[^"]*gs_prf_in[^"]*"[^>]*>([^<]+)<', html)
            if aff_match:
                affil = aff_match.group(1).strip()
                if affil and len(affil) > 2:
                    findings.append(Finding(
                        kind="identity", source="academic_research_intel",
                        title=f"Google Scholar affiliation: {affil[:80]}",
                        url=f"https://scholar.google.com/citations?user={handle}",
                        snippet=f"Affiliation: {affil}",
                        evidence="body_named", tier=1,
                        data={"class": "employer", "value": affil, "platform": "google_scholar"},
                    ))
    except Exception:
        pass

    # 2. Semantic Scholar author search (keyless public API)
    try:
        ss_resp = await client.get(
            "https://api.semanticscholar.org/graph/v1/author/search",
            params={
                "query": handle,
                "fields": "name,affiliations,paperCount,citationCount,hIndex",
            },
            headers={"Accept": "application/json"},
        )
        if ss_resp.status_code == 200:
            ss_data = ss_resp.json() or {}
            authors = ss_data.get("data") or []
            if authors:
                top = authors[0]
                ss_name = (top.get("name") or "").strip()
                paper_count = top.get("paperCount") or 0
                cite_count = top.get("citationCount") or 0
                h_index = top.get("hIndex") or 0
                affiliations = top.get("affiliations") or []
                author_id = top.get("authorId") or ""

                if ss_name and ss_name.lower() not in (handle.lower(), ""):
                    findings.append(Finding(
                        kind="identity", source="academic_research_intel",
                        title=f"Semantic Scholar: {ss_name}",
                        url=f"https://www.semanticscholar.org/author/{author_id}" if author_id else "https://semanticscholar.org",
                        snippet=f"papers={paper_count} citations={cite_count} h={h_index}",
                        evidence="body_named", tier=1,
                        data={"class": "name", "value": ss_name, "platform": "semantic_scholar"},
                    ))

                if affiliations:
                    aff_name = affiliations[0].get("name") or "" if isinstance(affiliations[0], dict) else str(affiliations[0])
                    if aff_name:
                        findings.append(Finding(
                            kind="identity", source="academic_research_intel",
                            title=f"Semantic Scholar affiliation: {aff_name[:80]}",
                            url=f"https://www.semanticscholar.org/author/{author_id}" if author_id else "https://semanticscholar.org",
                            snippet=f"Semantic Scholar: affiliation={aff_name}",
                            evidence="body_named", tier=1,
                            data={"class": "employer", "value": aff_name, "platform": "semantic_scholar"},
                        ))

                if paper_count:
                    findings.append(Finding(
                        kind="signal", source="academic_research_intel",
                        title=f"Semantic Scholar: {paper_count} papers, {cite_count} citations",
                        url=f"https://www.semanticscholar.org/author/{author_id}" if author_id else "https://semanticscholar.org",
                        snippet=f"papers={paper_count} citations={cite_count} h-index={h_index}",
                        evidence="handle_only", tier=2,
                        data={"class": "metric", "value": f"papers={paper_count}", "platform": "semantic_scholar"},
                    ))
    except Exception:
        pass

    # 3. ORCID registry (search by email or name)
    if is_email:
        try:
            orcid_query = f"email:{seed}"
            orcid_resp = await client.get(
                "https://pub.orcid.org/v3.0/search",
                params={"q": orcid_query, "rows": "5"},
                headers={"Accept": "application/json"},
            )
            if orcid_resp.status_code == 200:
                orcid_data = orcid_resp.json() or {}
                results = orcid_data.get("result") or []
                for r in results[:2]:
                    orcid_id_obj = r.get("orcid-identifier") or {}
                    orcid_id = orcid_id_obj.get("path") or ""
                    if orcid_id:
                        findings.append(Finding(
                            kind="identity", source="academic_research_intel",
                            title=f"ORCID: {orcid_id}",
                            url=f"https://orcid.org/{orcid_id}",
                            snippet=f"ORCID registry: found via email",
                            evidence="body_named", tier=1,
                            data={"class": "record", "value": orcid_id, "field": "orcid_id", "platform": "orcid"},
                        ))
        except Exception:
            pass

    # 4. OpenAlex author search (completely open, no key)
    try:
        oa_resp = await client.get(
            "https://api.openalex.org/authors",
            params={"search": handle, "per-page": "3"},
            headers={"Accept": "application/json"},
        )
        if oa_resp.status_code == 200:
            oa_data = oa_resp.json() or {}
            oa_results = oa_data.get("results") or []
            if oa_results:
                top_oa = oa_results[0]
                oa_name = (top_oa.get("display_name") or "").strip()
                oa_works = top_oa.get("works_count") or 0
                oa_cited = top_oa.get("cited_by_count") or 0
                oa_id = top_oa.get("id") or ""
                # Institution
                oa_inst = ((top_oa.get("last_known_institution") or {}).get("display_name") or "").strip()

                if oa_name and oa_name.lower() not in (handle.lower(), ""):
                    findings.append(Finding(
                        kind="identity", source="academic_research_intel",
                        title=f"OpenAlex author: {oa_name}",
                        url=oa_id if oa_id.startswith("http") else "https://openalex.org",
                        snippet=f"OpenAlex: {oa_works} works, {oa_cited} cited by",
                        evidence="body_named", tier=1,
                        data={"class": "name", "value": oa_name, "platform": "openalex"},
                    ))

                if oa_inst:
                    findings.append(Finding(
                        kind="identity", source="academic_research_intel",
                        title=f"OpenAlex institution: {oa_inst[:80]}",
                        url=oa_id if oa_id.startswith("http") else "https://openalex.org",
                        snippet=f"OpenAlex last known institution: {oa_inst}",
                        evidence="body_named", tier=1,
                        data={"class": "employer", "value": oa_inst, "platform": "openalex"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"academic_research_intel: no academic data for {handle}")
    return ModuleResult(findings=findings)
