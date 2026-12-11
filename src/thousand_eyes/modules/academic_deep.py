"""Academic identity deep search — research papers, citations, institutions.

Academic people leave very detailed public trails:

  1. ORCID (already covered in orcid arm) — extend with:
     GET https://orcid.org/{orcid-id}/public-record.json
     Returns: employment history, education, funding, works (papers)
     Full employment history with institutions + dates!

  2. Google Scholar (via scholar.google.com):
     GET https://scholar.google.com/citations?user={id}&hl=en
     Returns: citation count, h-index, coauthor names
     All public — keyless
     But Google Scholar ID is numeric... need to find it first

  3. ResearchGate (keyless scrape):
     GET https://www.researchgate.net/profile/{Handle}
     og:title: "{Full Name} - {Title} - {University}"
     Returns: position, institution, paper count, citation count

  4. Academia.edu (keyless):
     GET https://independent.academia.edu/{Handle}
     GET https://{university}.academia.edu/{Handle}
     og:title: "{Name} - {University}"

  5. Semantic Scholar (keyless API — already in semantic_scholar arm but extend):
     GET https://api.semanticscholar.org/graph/v1/author/search?query={name}
     Returns: authorId, name, affiliations, paperCount, citationCount
     GET https://api.semanticscholar.org/graph/v1/author/{id}?fields=affiliations,homepage,papers
     Returns: affiliations (institution names!), homepage URL

  6. OpenAlex (open scholarly data):
     GET https://api.openalex.org/authors?search={name}
     Returns: works_count, cited_by_count, last_known_institution
     GET https://api.openalex.org/authors?filter=display_name.search:{name}
     last_known_institution.display_name = current affiliation!

  7. CrossRef (DOI registry — publisher data):
     GET https://api.crossref.org/works?query.author={name}&rows=3
     Returns: paper titles, DOIs, affiliations, ORCID in author list

  8. DBLP (Computer Science bibliography):
     GET https://dblp.org/search/author/api?q={name}&h=5&format=json
     Returns: author matches with homepage URL, affiliation

  9. arXiv (preprint server):
     GET http://export.arxiv.org/api/query?search_query=au:{handle}&max_results=3
     Returns: paper titles, DOIs, affiliations

  10. PubMed (biomedical):
      GET https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term={name}[Author]&retmax=1&retmode=json
      Returns: paper count for author
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from ..http import Client
from ..models import Finding, ModuleResult


async def academic_deep(client: Client, seed: str) -> ModuleResult:
    """Deep academic identity: ResearchGate, OpenAlex, DBLP, arXiv, CrossRef."""
    seed_clean = seed.strip()
    if not seed_clean:
        return ModuleResult(skipped="academic_deep: no seed")

    # Determine if handle or name
    is_name = " " in seed_clean or "." in seed_clean.split()[-1] if seed_clean else False
    handle = seed_clean.lstrip("@").replace(" ", "_")
    name = seed_clean

    findings: list[Finding] = []

    # 1. ResearchGate profile scrape
    try:
        rg_resp = await client.get(
            "https://www.researchgate.net/profile/" + handle.replace(" ", "_"),
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if rg_resp.status_code == 200:
            html = rg_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,300})"', html)
            if og_title_m:
                rg_name = og_title_m.group(1).strip()
                rg_desc = og_desc_m.group(1).strip() if og_desc_m else ""

                # "Name - PhD - University of X" or "Name - Research Scientist - Company"
                name_m = re.match(r'^([^-]+?)(?:\s*-\s*(.+?))?(?:\s*-\s*(.+?))?$', rg_name)
                rg_full_name = name_m.group(1).strip() if name_m else rg_name
                rg_title = name_m.group(2).strip() if (name_m and name_m.group(2)) else ""
                rg_institution = name_m.group(3).strip() if (name_m and name_m.group(3)) else ""

                if rg_full_name and "researchgate" not in rg_full_name.lower():
                    findings.append(Finding(
                        kind="identity", source="academic_deep",
                        title="ResearchGate: " + rg_full_name
                              + (" — " + rg_title if rg_title else "")
                              + (" @ " + rg_institution[:30] if rg_institution else ""),
                        url="https://www.researchgate.net/profile/" + handle,
                        snippet="ResearchGate: name=" + rg_full_name + " title=" + rg_title
                                + " institution=" + rg_institution,
                        evidence="profile_page", tier=1,
                        data={"class": "identity", "platform": "researchgate"},
                    ))

                    if rg_institution:
                        findings.append(Finding(
                            kind="signal", source="academic_deep",
                            title="Academic institution: " + rg_institution,
                            url="https://www.researchgate.net/profile/" + handle,
                            snippet="ResearchGate: institution=" + rg_institution,
                            evidence="profile_page", tier=1,
                            data={"class": "education", "value": rg_institution},
                        ))
    except Exception:
        pass

    # 2. OpenAlex author search
    try:
        oa_data = await client.get_json(
            "https://api.openalex.org/authors",
            params={
                "filter": "display_name.search:" + name,
                "per_page": "3",
            },
            timeout=5.0,
        )
        if isinstance(oa_data, dict):
            results = oa_data.get("results") or []
            for author in results[:2]:
                oa_name = author.get("display_name") or ""
                oa_works = author.get("works_count") or 0
                oa_cites = author.get("cited_by_count") or 0
                oa_inst = (author.get("last_known_institution") or {}).get("display_name") or ""
                oa_orcid = author.get("orcid") or ""
                oa_homepage = (author.get("x_concepts") or [{}])[0].get("display_name") or ""

                if oa_name and oa_works > 0:
                    findings.append(Finding(
                        kind="signal", source="academic_deep",
                        title="OpenAlex: " + oa_name + " — " + str(oa_works) + " works, "
                              + str(oa_cites) + " citations",
                        url="https://openalex.org/works?filter=author.display_name.search:" + oa_name.replace(" ", "+"),
                        snippet="OpenAlex: name=" + oa_name + " works=" + str(oa_works)
                                + " cites=" + str(oa_cites) + " inst=" + oa_inst,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "openalex"},
                    ))

                    if oa_inst:
                        findings.append(Finding(
                            kind="signal", source="academic_deep",
                            title="Academic institution (OpenAlex): " + oa_inst,
                            url="https://openalex.org/",
                            snippet="OpenAlex: last_known_institution=" + oa_inst,
                            evidence="api_check", tier=1,
                            data={"class": "education", "value": oa_inst},
                        ))

                    if oa_orcid:
                        orcid_id = oa_orcid.split("/")[-1]
                        findings.append(Finding(
                            kind="identity", source="academic_deep",
                            title="ORCID from OpenAlex: " + orcid_id,
                            url=oa_orcid,
                            snippet="OpenAlex: orcid=" + orcid_id,
                            evidence="api_check", tier=1,
                            data={"class": "identifier", "value": orcid_id},
                        ))
                    break
    except Exception:
        pass

    # 3. DBLP (Computer Science bibliography)
    try:
        dblp_data = await client.get_json(
            "https://dblp.org/search/author/api",
            params={"q": name, "h": "5", "format": "json"},
            timeout=4.0,
        )
        if isinstance(dblp_data, dict):
            hits = (dblp_data.get("result") or {}).get("hits") or {}
            hit_list = hits.get("hit") or []
            for hit in hit_list[:2]:
                info = hit.get("info") or {}
                dblp_name = info.get("author") or ""
                dblp_url = info.get("url") or ""

                if dblp_name:
                    findings.append(Finding(
                        kind="signal", source="academic_deep",
                        title="DBLP (CS bibliography): " + dblp_name,
                        url=dblp_url or "https://dblp.org/search?q=" + name,
                        snippet="DBLP: author=" + dblp_name + " url=" + dblp_url,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "dblp"},
                    ))
                    break
    except Exception:
        pass

    # 4. arXiv author search
    try:
        arxiv_resp = await client.get(
            "http://export.arxiv.org/api/query",
            params={"search_query": "au:" + name, "max_results": "2"},
            timeout=4.0,
        )
        if arxiv_resp.status_code == 200:
            xml_text = arxiv_resp.text
            # Parse simple XML for entry count and titles
            entries = re.findall(r'<entry>', xml_text)
            total_m = re.search(r'<opensearch:totalResults>(\d+)</opensearch:totalResults>', xml_text)
            total = total_m.group(1) if total_m else str(len(entries))

            if entries and int(total) > 0:
                # Get paper title
                title_m = re.search(r'<title>([^<]{5,100})</title>', xml_text)
                paper_title = title_m.group(1).strip() if title_m else ""

                findings.append(Finding(
                    kind="signal", source="academic_deep",
                    title="arXiv: " + total + " papers by " + name,
                    url="https://arxiv.org/search/?searchtype=author&term=" + name.replace(" ", "+"),
                    snippet="arXiv: total=" + total + " papers | latest: " + paper_title[:60],
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "arxiv"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="academic_deep: no academic data for: " + seed_clean)
    return ModuleResult(findings=findings)
