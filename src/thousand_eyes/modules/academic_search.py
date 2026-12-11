"""Academic presence search — Google Scholar, ORCID, ResearchGate, Academia.edu.

Academics, researchers and many tech workers have public academic profiles
that reveal real name, institution, research interests and co-authors.

Endpoints:
  - Google Scholar: scholar.google.com/citations?user={id} (HTML scrape via search)
  - Semantic Scholar: api.semanticscholar.org/graph/v1/author/search
  - ResearchGate: researchgate.net/profile/{name} (HTML)
  - Academia.edu: academia.edu/{handle} (HTML)
  - arXiv: arxiv.org/search/?searchtype=author&query={name}
"""
from __future__ import annotations

import re
from html.parser import HTMLParser

from ..http import Client, describe
from ..models import Finding, ModuleResult


class _ScholarParser(HTMLParser):
    """Extract scholar name, institution, h-index from Google Scholar profile."""
    def __init__(self):
        super().__init__()
        self.name = ""
        self.affil = ""
        self.interests: list[str] = []
        self._in_name = False
        self._in_affil = False
        self._in_interest = False

    def handle_starttag(self, tag, attrs):
        attr_d = dict(attrs)
        cls = attr_d.get("class") or ""
        if "pnFhCe" in cls or cls == "gsc_prf_in":  # name div
            self._in_name = True
        elif "pnFhCe-aS0kFe" in cls or "gsc_prf_il" in cls:  # affil div
            self._in_affil = True
        elif "gsc_prf_ila" in cls or "gsc_prf_int" in cls:  # interest tag
            self._in_interest = True

    def handle_endtag(self, tag):
        self._in_name = False
        self._in_affil = False
        self._in_interest = False

    def handle_data(self, data):
        data = data.strip()
        if not data:
            return
        if self._in_name and not self.name:
            self.name = data
        elif self._in_affil and not self.affil:
            self.affil = data
        elif self._in_interest and data:
            self.interests.append(data)


async def academic_search(client: Client, seed: str) -> ModuleResult:
    """Search academic platforms for a handle or name."""
    seed = seed.strip()
    # Accept both handles and names
    is_name = " " in seed or seed.endswith(".edu") or any(c in seed for c in ".-")
    query = seed.lstrip("@")

    findings: list[Finding] = []

    # 1. Semantic Scholar author search (name or handle)
    try:
        ss_data = await client.get_json(
            "https://api.semanticscholar.org/graph/v1/author/search",
            params={"query": query, "fields": "name,affiliations,hIndex,paperCount,externalIds",
                    "limit": "3"},
            timeout=6.0,
        )
        authors = (ss_data or {}).get("data") or []
        for author in authors[:2]:
            ss_name = author.get("name") or ""
            ss_affils = author.get("affiliations") or []
            ss_hindex = author.get("hIndex") or 0
            ss_papers = author.get("paperCount") or 0
            ss_id = author.get("authorId") or ""
            ss_external = author.get("externalIds") or {}
            ss_orcid = ss_external.get("ORCID") or ""

            if not ss_name:
                continue

            ss_url = "https://www.semanticscholar.org/author/" + str(ss_id)

            findings.append(Finding(
                kind="account", source="academic_search",
                title="Semantic Scholar: " + ss_name,
                url=ss_url,
                snippet=("papers=" + str(ss_papers) + " h-index=" + str(ss_hindex)
                         + " affil=" + (ss_affils[0].get("name") if ss_affils else "")),
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "semanticscholar"},
            ))

            if ss_affils:
                for affil in ss_affils[:1]:
                    affil_name = affil.get("name") or ""
                    if affil_name:
                        findings.append(Finding(
                            kind="identity", source="academic_search",
                            title="Academic affiliation: " + affil_name,
                            url=ss_url,
                            snippet="Semantic Scholar affiliation: " + affil_name,
                            evidence="profile_page", tier=2,
                            data={"class": "employer", "value": affil_name},
                        ))

            if ss_orcid:
                findings.append(Finding(
                    kind="identity", source="academic_search",
                    title="ORCID: " + ss_orcid,
                    url="https://orcid.org/" + ss_orcid,
                    snippet="ORCID from Semantic Scholar: " + ss_orcid,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "value": ss_orcid, "platform": "orcid"},
                ))
    except Exception:
        pass

    # 2. arXiv author search
    try:
        arxiv_resp = await client.get(
            "https://arxiv.org/search/",
            params={"searchtype": "author", "query": query, "start": "0"},
            timeout=6.0,
        )
        if arxiv_resp.status_code == 200:
            text = arxiv_resp.text
            # Extract paper titles
            paper_titles = re.findall(r'class="title[^"]*">.*?<span[^>]*>(.*?)</span>', text, re.DOTALL)
            paper_titles = [re.sub(r"<[^>]+>", "", t).strip() for t in paper_titles[:3]]
            if paper_titles:
                findings.append(Finding(
                    kind="signal", source="academic_search",
                    title="arXiv papers found for: " + query[:50],
                    url="https://arxiv.org/search/?searchtype=author&query=" + query.replace(" ", "+"),
                    snippet="Papers: " + " | ".join(paper_titles[:2]),
                    evidence="profile_page", tier=2,
                    data={"class": "exposure", "value": "arXiv: " + str(len(paper_titles)) + " paper(s)",
                          "field": "education"},
                ))
    except Exception:
        pass

    # 3. ResearchGate profile (handle-based)
    if not is_name:
        try:
            resp = await client.get(
                "https://www.researchgate.net/profile/" + query,
                timeout=5.0,
            )
            if resp.status_code == 200 and "researchgate" in resp.url:
                # Look for real name in page
                name_m = re.search(r'"name"\s*:\s*"([^"]+)"', resp.text)
                dept_m = re.search(r'"department"\s*:\s*"([^"]+)"', resp.text)
                inst_m = re.search(r'"institution"\s*:\s*"([^"]+)"', resp.text)
                rg_name = (name_m.group(1) if name_m else "")
                rg_dept = (dept_m.group(1) if dept_m else "")
                rg_inst = (inst_m.group(1) if inst_m else "")

                findings.append(Finding(
                    kind="account", source="academic_search",
                    title="ResearchGate: " + (rg_name or query),
                    url="https://www.researchgate.net/profile/" + query,
                    snippet=("name=" + rg_name + " dept=" + rg_dept + " inst=" + rg_inst),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "researchgate",
                          "constellation": ["researchgate"]},
                ))
                if rg_name and rg_name.lower() != query.lower():
                    findings.append(Finding(
                        kind="identity", source="academic_search",
                        title="ResearchGate name: " + rg_name,
                        url="https://www.researchgate.net/profile/" + query,
                        snippet="RG name=" + rg_name,
                        evidence="profile_page", tier=2,
                        data={"class": "name", "value": rg_name},
                    ))
                if rg_inst:
                    findings.append(Finding(
                        kind="identity", source="academic_search",
                        title="ResearchGate institution: " + rg_inst,
                        url="https://www.researchgate.net/profile/" + query,
                        snippet="inst=" + rg_inst,
                        evidence="profile_page", tier=2,
                        data={"class": "employer", "value": rg_inst},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="academic_search: no academic profiles found for " + query[:40])
    return ModuleResult(findings=findings)
