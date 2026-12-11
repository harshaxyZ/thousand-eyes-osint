"""Academic network intelligence — research networks, academic citations.

Deep academic OSINT beyond basic profile lookup:

  1. ResearchGate (keyless!):
     GET https://www.researchgate.net/profile/{handle}
     og:title: "{Full Name} - {Institution} | ResearchGate"
     og:description: "{position}, {research interest}"

  2. Academia.edu (keyless!):
     GET https://www.academia.edu/people/search?utf8=%E2%9C%93&q={name}
     Returns: search results with names and institutions

     Direct profile:
     GET https://independent.academia.edu/{handle}
     og:title: "{Full Name} | Academia.edu"

  3. Google Scholar ID link (keyless!):
     GET https://scholar.google.com/citations?user={id}
     But ID is hard to find without auth

     Via ORCID: linked Google Scholar IDs

  4. Mendeley (keyless!):
     GET https://www.mendeley.com/profiles/{handle}/
     og:title: "{Full Name} | Mendeley"

  5. Figshare (keyless!):
     GET https://figshare.com/authors/{handle}
     og:title: "{Full Name} | Figshare"

  6. PubMed Author (keyless!):
     GET https://pubmed.ncbi.nlm.nih.gov/?term={name}[au]&format=summary
     Returns: publications by author (can confirm affiliation!)

     GET https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term={name}[au]&retmax=1&usehistory=y&retmode=json
     Returns: article count for author!

  7. arXiv (keyless!):
     GET https://arxiv.org/search/?searchtype=author&query={name}
     Returns: preprints by author

     GET https://export.arxiv.org/api/query?search_query=au:{name}&max_results=3
     Returns: arXiv preprints with affiliations!

  8. ORCID API (already in academic_intel.py):
     Already handled

  9. Semantic Scholar (already in academic_intel.py):
     Already handled

  10. DBLP (CS papers, keyless!):
       GET https://dblp.org/search/author/api?q={name}&h=5&format=json
       Returns: CS authors with affiliations!

STRATEGY: ResearchGate og: (name + institution!), arXiv (name + affiliation!), PubMed count, DBLP
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def academic_network_intel(client: Client, seed: str) -> ModuleResult:
    """Academic network: ResearchGate (name + institution!), arXiv affiliation, DBLP CS authors."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="academic_network_intel: no handle")

    findings: list[Finding] = []

    # 1. ResearchGate profile
    try:
        rg_resp = await client.get(
            "https://www.researchgate.net/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rg_resp.status_code == 200:
            html = rg_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "ResearchGate" in og_title:
                # Format: "{Full Name} - {Institution} | ResearchGate"
                profile = og_title.replace("| ResearchGate", "").strip()
                parts = profile.split(" - ", 1)
                full_name = parts[0].strip()
                institution = parts[1].strip() if len(parts) > 1 else ""

                if full_name and full_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="academic_network_intel",
                        title="ResearchGate: " + full_name
                              + (" @ " + institution[:40] if institution else ""),
                        url="https://www.researchgate.net/profile/" + handle,
                        snippet="ResearchGate: name=" + full_name
                                + (" institution=" + institution[:50] if institution else "")
                                + (" desc=" + og_desc[:50] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "researchgate",
                              "value": handle,
                              "real_name": full_name,
                              "institution": institution},
                    ))

                    if len(full_name.split()) >= 2:
                        findings.append(Finding(
                            kind="identity", source="academic_network_intel",
                            title="ResearchGate real name: " + full_name,
                            url="https://www.researchgate.net/profile/" + handle,
                            snippet="ResearchGate: og_name=" + full_name,
                            evidence="page_check", tier=1,
                            data={"class": "identity", "value": "real_name=" + full_name},
                            emit_lead={"kind": "name", "value": full_name},
                        ))
    except Exception:
        pass

    # 2. arXiv author search (preprints with affiliations!)
    # Only for handles that look like a name
    if " " in handle or handle.replace("-", " ").replace(".", " ").count(" ") >= 1:
        name_for_arxiv = handle.replace("-", " ").replace(".", " ")
        try:
            arxiv_data = await client.get_json(
                "https://export.arxiv.org/api/query?search_query=au:"
                + quote_plus(name_for_arxiv) + "&max_results=2",
            )
            # arXiv returns Atom XML, not JSON — parse as text
        except Exception:
            pass

        try:
            arxiv_resp = await client.get(
                "https://export.arxiv.org/api/query?search_query=au:"
                + quote_plus(name_for_arxiv) + "&max_results=2",
            )
            if arxiv_resp.status_code == 200:
                xml_text = arxiv_resp.text
                total_m = re.search(r'<opensearch:totalResults[^>]*>(\d+)</opensearch:totalResults>', xml_text)
                total = int(total_m.group(1)) if total_m else 0

                if total > 0:
                    # Extract affiliation from first entry
                    affil_m = re.search(r'<arxiv:affiliation[^>]*>([^<]+)</arxiv:affiliation>', xml_text)
                    affiliation = affil_m.group(1).strip() if affil_m else ""

                    findings.append(Finding(
                        kind="signal", source="academic_network_intel",
                        title="arXiv: " + str(total) + " paper(s) by " + name_for_arxiv
                              + (" @ " + affiliation[:40] if affiliation else ""),
                        url="https://arxiv.org/search/?searchtype=author&query=" + quote_plus(name_for_arxiv),
                        snippet="arXiv: author=" + name_for_arxiv + " papers=" + str(total)
                                + (" affiliation=" + affiliation[:50] if affiliation else ""),
                        evidence="api_check", tier=1,
                        data={"class": "affiliation",
                              "value": "arxiv_papers=" + str(total) + " author=" + name_for_arxiv
                                       + (" affiliation=" + affiliation if affiliation else "")},
                    ))
        except Exception:
            pass

    # 3. DBLP CS author search (keyless!)
    try:
        dblp_data = await client.get_json(
            "https://dblp.org/search/author/api?q=" + quote_plus(handle) + "&h=3&format=json",
        )
        if isinstance(dblp_data, dict):
            result = dblp_data.get("result") or {}
            hits = result.get("hits") or {}
            hit_items = hits.get("hit") or []
            total = (hits.get("@total") or "0")

            if int(str(total)) > 0:
                for item in (hit_items[:2] if isinstance(hit_items, list) else []):
                    if not isinstance(item, dict):
                        continue
                    info = item.get("info") or {}
                    author_name = info.get("author") or ""
                    url = info.get("url") or ""

                    if author_name and handle.split()[0].lower() in author_name.lower():
                        findings.append(Finding(
                            kind="signal", source="academic_network_intel",
                            title="DBLP CS: " + author_name,
                            url=url or "https://dblp.org/search?q=" + quote_plus(handle),
                            snippet="DBLP: author=" + author_name,
                            evidence="api_check", tier=2,
                            data={"class": "identity",
                                  "value": "dblp_author=" + author_name},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="academic_network_intel: no academic data for: " + handle)
    return ModuleResult(findings=findings)
