"""Academic intelligence — ORCID, Semantic Scholar, Google Scholar, ResearchGate.

Academic OSINT is powerful for people in science, research, medicine, academia:

  1. ORCID (keyless!):
     GET https://pub.orcid.org/v3.0/search?q={name}&rows=5
     Content-Type: application/json
     Returns: ORCID iDs for people with this name!
     GET https://pub.orcid.org/v3.0/{orcid-id}/person
     Returns: given-name, family-name, emails (sometimes!), urls, keywords

  2. Semantic Scholar (keyless!):
     GET https://api.semanticscholar.org/graph/v1/author/search?query={name}&fields=name,affiliations,paperCount,hIndex
     Returns: authors matching name with affiliation (university/company!)
     and h-index (academic impact score)

  3. Google Scholar (scrape, often blocked):
     GET https://scholar.google.com/scholar?q=author:{name}
     Often requires CAPTCHA

  4. ResearchGate (scrape):
     GET https://www.researchgate.net/profile/{name-id}
     Shows: institution, publications, expertise, followers

  5. Academia.edu:
     GET https://www.academia.edu/search?q={name}
     Shows: institution, interests

  6. DBLP (CS papers, keyless!):
     GET https://dblp.org/search/author/api?q={name}&h=5&format=json
     Returns: authors matching name with their paper URLs
     Author URL → GET author info with affiliation!

  7. CrossRef (DOI resolution, keyless!):
     GET https://api.crossref.org/works?query.author={name}&rows=3
     Returns: papers by author with:
     - author names and ORCIDs
     - publisher, DOI, URL
     - institution affiliation from ORCID metadata

  8. PubMed (medical/biomedical papers):
     GET https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term={name}[author]&retmode=json
     Returns: paper IDs

  9. arXiv (physics/math/CS papers):
     GET https://export.arxiv.org/search/?searchtype=author&query={name}
     Returns: papers with author affiliation!

  10. HAL (French open science archive):
      GET https://api.archives-ouvertes.fr/search/?q=authFirstName_s:{first}+authLastName_s:{last}&fl=authFullName_s,labStructName_s&rows=3

STRATEGY: Semantic Scholar (best keyless!) + ORCID + DBLP
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def academic_intel(client: Client, seed: str) -> ModuleResult:
    """Academic intel: Semantic Scholar affiliation, ORCID profile, DBLP papers."""
    name = seed.strip()
    if not name or "@" in name:
        return ModuleResult(skipped="academic_intel: need full name")

    findings: list[Finding] = []

    # 1. Semantic Scholar (best free academic source)
    try:
        ss_data = await client.get_json(
            "https://api.semanticscholar.org/graph/v1/author/search",
            params={
                "query": name,
                "fields": "name,affiliations,paperCount,hIndex,externalIds",
                "limit": "5",
            },
            headers={"Accept": "application/json"},
        )
        if isinstance(ss_data, dict):
            authors = ss_data.get("data") or []
            for author in authors[:2]:
                ss_name = author.get("name") or ""
                affiliations = author.get("affiliations") or []
                paper_count = author.get("paperCount") or 0
                h_index = author.get("hIndex") or 0
                author_id = author.get("authorId") or ""
                external_ids = author.get("externalIds") or {}
                orcid = external_ids.get("ORCID") or ""

                # Only include if name roughly matches
                if not ss_name:
                    continue
                name_parts = name.lower().split()
                ss_name_lower = ss_name.lower()
                if not any(p in ss_name_lower for p in name_parts):
                    continue

                affil_str = ", ".join(affiliations[:2]) if affiliations else ""

                findings.append(Finding(
                    kind="identity", source="academic_intel",
                    title="Academic: " + ss_name
                          + (" (" + affil_str + ")" if affil_str else "")
                          + (" [" + str(paper_count) + " papers, h=" + str(h_index) + "]" if paper_count else ""),
                    url="https://www.semanticscholar.org/author/" + (ss_name.replace(" ", "-") + "/" + author_id if author_id else ""),
                    snippet="SemanticScholar: name=" + ss_name
                            + (" affiliation=" + affil_str if affil_str else "")
                            + " papers=" + str(paper_count)
                            + " h_index=" + str(h_index),
                    evidence="api_check", tier=1,
                    data={"class": "employer",
                          "value": "academic_affiliation=" + (affil_str or "")
                                   + " papers=" + str(paper_count)},
                ))

                if orcid:
                    findings.append(Finding(
                        kind="identity", source="academic_intel",
                        title="ORCID: " + orcid + " (" + ss_name + ")",
                        url="https://orcid.org/" + orcid,
                        snippet="SemanticScholar → ORCID=" + orcid,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "value": "orcid=" + orcid},
                    ))
    except Exception:
        pass

    # 2. DBLP author search (CS-focused)
    try:
        dblp_data = await client.get_json(
            "https://dblp.org/search/author/api",
            params={"q": name, "h": "3", "format": "json"},
        )
        if isinstance(dblp_data, dict):
            hits = ((dblp_data.get("result") or {}).get("hits") or {}).get("hit") or []
            for hit in hits[:2]:
                info = hit.get("info") or {}
                dblp_name = info.get("author") or ""
                dblp_url = info.get("url") or ""
                notes = info.get("notes") or {}

                if dblp_name:
                    findings.append(Finding(
                        kind="identity", source="academic_intel",
                        title="DBLP: " + dblp_name + " (CS researcher)",
                        url=dblp_url or "https://dblp.org/search?q=" + name.replace(" ", "+"),
                        snippet="DBLP: cs_researcher=" + dblp_name,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "value": "dblp_name=" + dblp_name},
                    ))
    except Exception:
        pass

    # 3. CrossRef author search (journal papers)
    try:
        cr_data = await client.get_json(
            "https://api.crossref.org/works",
            params={"query.author": name, "rows": "2", "select": "DOI,title,author,published"},
            headers={"User-Agent": "thousand-eyes-osint/1.0 (mailto:research@example.com)"},
        )
        if isinstance(cr_data, dict):
            items = (cr_data.get("message") or {}).get("items") or []
            if items:
                # Count papers
                total = (cr_data.get("message") or {}).get("total-results") or 0
                if total > 0:
                    # Get affiliation from first paper's author
                    for paper in items[:1]:
                        authors_list = paper.get("author") or []
                        for author in authors_list[:3]:
                            first = (author.get("given") or "").strip()
                            last = (author.get("family") or "").strip()
                            full = (first + " " + last).strip()
                            # Check if this author matches our search
                            if name.lower().split()[-1] in last.lower():
                                affiliations = author.get("affiliation") or []
                                if affiliations:
                                    affil = (affiliations[0].get("name") or "").strip()
                                    if affil:
                                        findings.append(Finding(
                                            kind="signal", source="academic_intel",
                                            title="CrossRef affiliation: " + affil,
                                            url="https://api.crossref.org/works?query.author=" + name.replace(" ", "+"),
                                            snippet="CrossRef: paper_author=" + full + " affiliation=" + affil,
                                            evidence="api_check", tier=1,
                                            data={"class": "employer",
                                                  "value": "crossref_affiliation=" + affil},
                                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="academic_intel: no academic records for: " + name)
    return ModuleResult(findings=findings)
