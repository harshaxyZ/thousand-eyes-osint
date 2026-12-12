"""Academic, education, and research platform intelligence.

Academics and researchers leave rich identity traces on academic platforms.

Sources:
  1. ORCID (keyless! — open researcher IDs):
     GET https://orcid.org/{orcid-id}
     ORCID API (keyless!):
     GET https://pub.orcid.org/v3.0/{orcid-id}/person
     Returns: { name: { given-names, family-name }, biography, emails, ... }
     Real name + affiliation!

     But we can also search by name/handle:
     GET https://pub.orcid.org/v3.0/search/?q={handle}&rows=5
     Returns: ORCID iD for matching researchers

  2. Academia.edu (keyless!):
     GET https://www.academia.edu/people/search?utf8=✓&q={handle}
     Shows researchers with matching names
     Or: GET https://independent.academia.edu/{handle}
     og:title: "{Full Name} - Academia.edu" ← REAL NAME!

  3. ResearchGate (keyless! — already in regional_social_intel.py) — SKIP

  4. Google Scholar (scraping — anti-bot) — SKIP

  5. Semantic Scholar (keyless!):
     GET https://api.semanticscholar.org/graph/v1/author/search?query={handle}&fields=name,affiliations,homepage,paperCount
     Returns: { data: [{ authorId, name, affiliations, homepage, paperCount }] }
     Real name + institution!

  6. Microsoft Academic (deprecated) — SKIP

  7. SSRN (social science research — keyless!):
     GET https://papers.ssrn.com/sol3/cf_dev/AbsByAuth.cfm?per_id={id}
     Requires numeric ID
     Author search: GET https://papers.ssrn.com/sol3/Results.cfm?RequestTimeout=50000&new_session=no&ntype=SSRN_Author_Name&query={name}

  8. arXiv (keyless!):
     GET https://arxiv.org/search/?query={handle}&searchtype=author&start=0
     Returns HTML with author information

  9. DBLP (computer science — keyless!):
     GET https://dblp.org/search/author/api?q={handle}&h=5&format=json
     Returns: { result: { hits: { hit: [{ info: { author, url } }] } } }
     Author name!

  10. Coursera (keyless!):
       GET https://www.coursera.org/instructor/{handle}
       og:title: "{Full Name} - Coursera Instructor" ← REAL NAME!
       Shows: courses taught, ratings

  11. Udemy (keyless!):
       GET https://www.udemy.com/user/{handle}
       og:title: "{Full Name} - Udemy" ← REAL NAME!
       Shows: courses, students, reviews

  12. edX (keyless!):
       GET https://www.edx.org/bio/{handle}
       og:title: "{Full Name} - edX" ← REAL NAME!

  13. Teachable (keyless!):
       GET https://{handle}.teachable.com
       Shows course creator

  14. Skillshare (keyless!):
       GET https://www.skillshare.com/en/user/{handle}
       og:title: "{Full Name} - Skillshare" ← REAL NAME!

STRATEGY: Semantic Scholar API (keyless! real name + institution!), DBLP API (keyless! CS author),
          Coursera instructor (real name!), Academia.edu (real name!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def academic_intel(client: Client, seed: str) -> ModuleResult:
    """Academic intel: Semantic Scholar API (real name!), DBLP (CS), Coursera instructor."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="academic_intel: no handle")

    findings: list[Finding] = []

    # 1. Semantic Scholar API (keyless! — real name + institution!)
    try:
        ss_data: Any = await client.get_json(
            "https://api.semanticscholar.org/graph/v1/author/search",
            params={"query": handle, "fields": "name,affiliations,homepage,paperCount", "limit": "3"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(ss_data, dict) and ss_data.get("data"):
            for author in (ss_data.get("data") or [])[:2]:
                ss_name = author.get("name") or ""
                ss_papers = author.get("paperCount") or 0
                ss_affiliations = author.get("affiliations") or []
                ss_affil = ss_affiliations[0].get("name") if ss_affiliations and isinstance(ss_affiliations[0], dict) else ""
                ss_home = author.get("homepage") or ""
                ss_id = author.get("authorId") or ""

                if ss_name and handle.lower() in ss_name.lower().replace(" ", "").replace("-", ""):
                    if ss_name.lower() != handle.lower():
                        emit = None
                        if ss_home:
                            dom_m = re.search(r'https?://([^/?#]+)', ss_home)
                            if dom_m:
                                emit = {"kind": "domain", "value": dom_m.group(1)}

                        findings.append(Finding(
                            kind="identity", source="academic_intel",
                            title="Semantic Scholar: " + ss_name
                                  + (" @ " + ss_affil if ss_affil else ""),
                            url="https://www.semanticscholar.org/author/" + ss_id if ss_id else "https://www.semanticscholar.org",
                            snippet="Semantic Scholar: name=" + ss_name
                                    + (" affiliation=" + ss_affil if ss_affil else "")
                                    + (" papers=" + str(ss_papers) if ss_papers else ""),
                            evidence="api_check", tier=1,
                            data={"class": "identity", "platform": "semantic_scholar",
                                  "value": handle,
                                  "real_name": ss_name,
                                  "affiliation": ss_affil,
                                  "homepage": ss_home},
                            emit_lead=emit,
                        ))
                        break
    except Exception:
        pass

    # 2. DBLP CS author search (keyless!)
    try:
        db_data: Any = await client.get_json(
            "https://dblp.org/search/author/api",
            params={"q": handle, "h": "5", "format": "json"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(db_data, dict):
            hits = ((db_data.get("result") or {}).get("hits") or {}).get("hit") or []
            for hit in hits[:2]:
                db_name = (hit.get("info") or {}).get("author") or ""
                db_url = (hit.get("info") or {}).get("url") or ""
                if db_name and handle.lower() in db_name.lower().replace(" ", "").replace("-", ""):
                    if db_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="academic_intel",
                            title="DBLP: " + db_name + " [CS researcher]",
                            url=db_url or "https://dblp.org",
                            snippet="DBLP: name=" + db_name + " [computer science publications]",
                            evidence="api_check", tier=1,
                            data={"class": "identity", "platform": "dblp",
                                  "value": handle,
                                  "real_name": db_name},
                        ))
                        break
    except Exception:
        pass

    # 3. Coursera instructor (real name!)
    try:
        co_resp = await client.get(
            "https://www.coursera.org/instructor/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if co_resp.status_code == 200:
            html3 = co_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            co_name = re.sub(r'\s*[-–]\s*Coursera.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if co_name and co_name.lower() != handle.lower() and "coursera" not in co_name.lower():
                findings.append(Finding(
                    kind="identity", source="academic_intel",
                    title="Coursera: @" + handle + " → " + co_name + " [instructor]",
                    url="https://www.coursera.org/instructor/" + handle,
                    snippet="Coursera: handle=" + handle + " name=" + co_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "coursera",
                          "value": handle,
                          "real_name": co_name},
                ))
    except Exception:
        pass

    # 4. Academia.edu (real name!)
    try:
        ac_resp = await client.get(
            "https://independent.academia.edu/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ac_resp.status_code == 200:
            html4 = ac_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            ac_name = re.sub(r'\s*[-–]\s*Academia\.edu.*$', '', og_title4, flags=re.IGNORECASE).strip()

            if ac_name and ac_name.lower() not in {handle.lower(), "academia", "academia.edu", ""} and "academia" not in ac_name.lower():
                findings.append(Finding(
                    kind="identity", source="academic_intel",
                    title="Academia.edu: @" + handle + " → " + ac_name,
                    url="https://independent.academia.edu/" + handle,
                    snippet="Academia.edu: handle=" + handle + " name=" + ac_name + " [academic researcher]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "academia_edu",
                          "value": handle, "real_name": ac_name},
                ))
    except Exception:
        pass

    # 5. ResearchGate (real name!)
    try:
        rg_resp = await client.get(
            "https://www.researchgate.net/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rg_resp.status_code == 200:
            html5 = rg_resp.text
            og_title_m5 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html5, re.IGNORECASE)
            og_title5 = og_title_m5.group(1).strip() if og_title_m5 else ""
            rg_name = re.sub(r'\s*[-–|]\s*ResearchGate.*$', '', og_title5, flags=re.IGNORECASE).strip()

            if rg_name and rg_name.lower() not in {handle.lower(), "researchgate", ""} and "researchgate" not in rg_name.lower():
                findings.append(Finding(
                    kind="identity", source="academic_intel",
                    title="ResearchGate: @" + handle + " → " + rg_name,
                    url="https://www.researchgate.net/profile/" + handle,
                    snippet="ResearchGate: handle=" + handle + " name=" + rg_name + " [academic publications]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "researchgate",
                          "value": handle, "real_name": rg_name},
                ))
    except Exception:
        pass

    # 6. ORCID API (if handle looks like ORCID iD: 0000-xxxx-xxxx-xxxx)
    import re as _re
    if _re.match(r'^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$', handle):
        try:
            from typing import Any
            orcid_data: Any = await client.get_json(
                "https://pub.orcid.org/v3.0/" + handle + "/person",
                headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"},
            )
            if isinstance(orcid_data, dict):
                name_data = orcid_data.get("name") or {}
                given = (name_data.get("given-names") or {}).get("value") or ""
                family = (name_data.get("family-name") or {}).get("value") or ""
                orcid_name = " ".join(filter(None, [given, family])).strip()
                biography_data = orcid_data.get("biography") or {}
                bio = biography_data.get("content") or ""

                if orcid_name:
                    findings.append(Finding(
                        kind="identity", source="academic_intel",
                        title="ORCID: " + handle + " → " + orcid_name,
                        url="https://orcid.org/" + handle,
                        snippet="ORCID: id=" + handle + " name=" + orcid_name
                                + (" bio=" + bio[:100] if bio else "") + " [verified researcher identity]",
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "orcid",
                              "value": handle, "real_name": orcid_name,
                              "orcid_id": handle},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="academic_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
