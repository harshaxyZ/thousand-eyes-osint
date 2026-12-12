"""Academic and research platform arms.

Covers academic social networks, citation tracking, researcher profiles.
All passive — public APIs and profile pages only.
"""

from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def academia_edu_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Academia.edu researcher profile lookup."""
        h = _h(seed)
        url = f"https://independent.academia.edu/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Academia.edu", " - Academia.edu")
        if not title or title.lower() in ("academia.edu", "academia", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="academia_edu_intel",
            title=f"Academia.edu: {h}",
            url=url,
            snippet=f"Academia.edu researcher: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "academia_edu", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def researchgate_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ResearchGate academic social network profile."""
        h = _h(seed)
        url = f"https://www.researchgate.net/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | ResearchGate", " - ResearchGate")
        if not title or title.lower() in ("researchgate", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="researchgate_intel",
            title=f"ResearchGate: {h}",
            url=url,
            snippet=f"ResearchGate researcher: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "researchgate", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def mendeley_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Mendeley academic reference manager profile."""
        h = _h(seed)
        url = f"https://www.mendeley.com/profiles/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "'s Profile | Mendeley", " | Mendeley")
        if not title or title.lower() in ("mendeley", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mendeley_intel",
            title=f"Mendeley: {h}",
            url=url,
            snippet=f"Mendeley academic profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mendeley", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def semantic_scholar_deep(client: Client, seed: str) -> ModuleResult:
    try:
        """Semantic Scholar AI-powered research profile (REST API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.semanticscholar.org/graph/v1/author/search?query={h}&fields=name,url,paperCount",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data_list = d.get("data", [])
        if not data_list:
            return ModuleResult()
        # Match by name fragment
        best = None
        h_low = h.lower().replace(".", " ").replace("-", " ").replace("_", " ")
        for author in data_list[:5]:
            name_low = str(author.get("name", "")).lower()
            if h_low in name_low or name_low.replace(" ", "") == h_low.replace(" ", ""):
                best = author
                break
        if not best:
            return ModuleResult()
        name = best.get("name") or h
        author_id = best.get("authorId") or ""
        url = best.get("url") or f"https://www.semanticscholar.org/author/{author_id}"
        papers = best.get("paperCount", 0)
        snippet = f"Semantic Scholar author: {name}"
        if papers:
            snippet += f" — {papers} papers"
        return ModuleResult(findings=[Finding(
            kind="account", source="semantic_scholar_deep",
            title=f"Semantic Scholar: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "semantic_scholar", "value": h,
                  "url": url, "display_name": name,
                  "real_name": name if " " in name else ""},
        )])
    except Exception:
        return ModuleResult()

async def arxiv_author_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """arXiv preprint author search via Atom API."""
        h = _h(seed)
        # Convert handle to likely name query (harsha_n → harsha n)
        query = h.replace("_", " ").replace("-", " ").replace(".", " ")
        r = await client.get(
            f"https://export.arxiv.org/api/query?searchtype=author&query={query}&max_results=3",
            headers={"Accept": "application/atom+xml"}
        )
        if r.status_code != 200 or "<entry>" not in r.text:
            return ModuleResult()
        # Parse first author entry
        title_m = re.search(r"<entry>.*?<title>(.*?)</title>", r.text, re.S)
        link_m = re.search(r'<id>(https://arxiv\.org/abs/[^<]+)</id>', r.text)
        if not title_m or not link_m:
            return ModuleResult()
        paper_title = title_m.group(1).strip()
        paper_url = link_m.group(1)
        author_url = f"https://arxiv.org/search/?searchtype=author&query={query}"
        return ModuleResult(findings=[Finding(
            kind="account", source="arxiv_author_intel",
            title=f"arXiv author: {h}",
            url=author_url,
            snippet=f"arXiv preprint author — latest: {paper_title[:80]}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "arxiv", "value": h,
                  "url": author_url, "display_name": query.title()},
        )])
    except Exception:
        return ModuleResult()

async def pubmed_author_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PubMed/NCBI author publication search via E-utilities."""
        h = _h(seed)
        query = h.replace("_", " ").replace("-", " ")
        # ESearch for author
        r = await client.get(
            f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
            f"?db=pubmed&term={query}[Author]&retmax=1&retmode=json",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        count = int(d.get("esearchresult", {}).get("count", 0))
        if count == 0:
            return ModuleResult()
        url = f"https://pubmed.ncbi.nlm.nih.gov/?term={query}%5BAuthor%5D"
        return ModuleResult(findings=[Finding(
            kind="account", source="pubmed_author_intel",
            title=f"PubMed author: {h}",
            url=url,
            snippet=f"PubMed/NCBI: {count} publication(s) attributed to '{query}'",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "pubmed", "value": h,
                  "url": url, "display_name": query.title()},
        )])
    except Exception:
        return ModuleResult()

async def ieee_xplore_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """IEEE Xplore author publication search."""
        h = _h(seed)
        query = h.replace("_", " ").replace("-", " ")
        url = f"https://ieeexplore.ieee.org/search/searchresult.jsp?queryText={query}&newsearch=true&searchType=Author"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for result count
        count_m = re.search(r'(\d[\d,]+)\s+Results?\s+for', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = count_m.group(1).replace(",", "")
        return ModuleResult(findings=[Finding(
            kind="account", source="ieee_xplore_intel",
            title=f"IEEE Xplore author: {h}",
            url=url,
            snippet=f"IEEE Xplore: {count} paper(s) attributed to '{query}'",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "ieee_xplore", "value": h,
                  "url": url, "display_name": query.title()},
        )])
    except Exception:
        return ModuleResult()

async def google_scholar_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Google Scholar: search for author and extract citation count."""
        h = _h(seed)
        url = f"https://scholar.google.com/scholar?q={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Extract result count from "About N results"
        count_m = re.search(r'About\s+([\d,]+)\s+results?', r.text, re.I)
        count = count_m.group(1).replace(",", "") if count_m else ""
        # Check profile link presence
        profile_m = re.search(r'href="(/citations\?[^"]+)"', r.text)
        profile_url = f"https://scholar.google.com{profile_m.group(1)}" if profile_m else url
        snippet = f"Google Scholar: results for '{h}'"
        if count:
            snippet += f" — about {count} results"
        if not count_m and not profile_m:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="google_scholar_deep_intel",
            title=f"Google Scholar: {h}",
            url=profile_url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "google_scholar", "value": h,
                  "url": profile_url, "result_count": count},
        )])
    except Exception:
        return ModuleResult()

async def semantic_scholar_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Semantic Scholar JSON API: author search with paper count, citations, h-index."""
        h = _h(seed)
        r = await client.get(
            f"https://api.semanticscholar.org/graph/v1/author/search?query={h}&fields=name,paperCount,citationCount,hIndex",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        data = d.get("data") or []
        if not data:
            return ModuleResult()
        first = data[0]
        name = first.get("name") or h
        paper_count = first.get("paperCount") or 0
        citations = first.get("citationCount") or 0
        h_index = first.get("hIndex") or 0
        author_id = first.get("authorId") or ""
        url = f"https://www.semanticscholar.org/author/{name.replace(' ', '-')}/{author_id}"
        snippet = f"Semantic Scholar: {name}"
        if paper_count:
            snippet += f" — {paper_count} papers"
        if citations:
            snippet += f", {citations} citations"
        if h_index:
            snippet += f", h-index {h_index}"
        return ModuleResult(findings=[Finding(
            kind="account", source="semantic_scholar_deep_intel",
            title=f"Semantic Scholar: {name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "semantic_scholar", "value": h,
                  "url": url, "real_name": name, "paper_count": paper_count,
                  "citations": citations, "h_index": h_index},
        )])
    except Exception:
        return ModuleResult()

async def ssrn_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """SSRN (Social Science Research Network) author profile lookup."""
        h = _h(seed)
        url = f"https://papers.ssrn.com/sol3/cf_dev/AbsByAuth.cfm?per_id={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " :: SSRN", " - SSRN")
        if not title or "ssrn" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ssrn_intel",
            title=f"SSRN: {h}",
            url=url, snippet=f"SSRN author: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ssrn", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def pubmed_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PubMed NCBI: author search, extract result count."""
        h = _h(seed)
        url = f"https://pubmed.ncbi.nlm.nih.gov/?term={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'(\d[\d,]+)\s+results?', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = count_m.group(1).replace(",", "")
        if int(count) == 0:
            return ModuleResult()
        snippet = f"PubMed: {count} publication result(s) for '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="pubmed_intel",
            title=f"PubMed: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "pubmed", "value": h,
                  "url": url, "result_count": count},
        )])
    except Exception:
        return ModuleResult()

async def arxiv_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """arXiv: author search via Atom/XML feed, extract result count."""
        h = _h(seed)
        r = await client.get(
            f"https://export.arxiv.org/find/all?searchtype=author&query={h}&start=0&max_results=5",
            headers={"Accept": "application/atom+xml"}
        )
        if r.status_code != 200:
            return ModuleResult()
        total_m = re.search(r'<opensearch:totalResults[^>]*>(\d+)</opensearch:totalResults>', r.text)
        count = total_m.group(1) if total_m else ""
        if not count or int(count) == 0:
            return ModuleResult()
        url = f"https://arxiv.org/search/?searchtype=author&query={h}"
        return ModuleResult(findings=[Finding(
            kind="account", source="arxiv_intel",
            title=f"arXiv: {h}",
            url=url, snippet=f"arXiv: {count} paper(s) by '{h}'",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "arxiv", "value": h,
                  "url": url, "result_count": count},
        )])
    except Exception:
        return ModuleResult()

async def orcid_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ORCID JSON API: researcher search with real name and work count."""
        h = _h(seed)
        r = await client.get(
            f"https://pub.orcid.org/v3.0/search?q=family-name:{h}&rows=5",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        num_found = d.get("num-found") or 0
        if num_found == 0:
            return ModuleResult()
        results = d.get("result") or []
        if not results:
            return ModuleResult()
        first = results[0]
        orcid_id = (first.get("orcid-identifier") or {}).get("path") or ""
        given = (first.get("person", {}).get("name", {}) or {}).get("given-names", {}) or {}
        family = (first.get("person", {}).get("name", {}) or {}).get("family-name", {}) or {}
        given_val = given.get("value") or "" if isinstance(given, dict) else ""
        family_val = family.get("value") or "" if isinstance(family, dict) else ""
        real_name = f"{given_val} {family_val}".strip() or h
        url = f"https://orcid.org/{orcid_id}" if orcid_id else f"https://orcid.org/orcid-search/search?searchQuery={h}"
        snippet = f"ORCID: {real_name} ({num_found} match(es))"
        if orcid_id:
            snippet += f" — ORCID: {orcid_id}"
        return ModuleResult(findings=[Finding(
            kind="account", source="orcid_deep_intel",
            title=f"ORCID: {real_name}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "orcid", "value": h,
                  "url": url, "real_name": real_name, "orcid_id": orcid_id},
        )])
    except Exception:
        return ModuleResult()

async def figshare_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Figshare research data repository: articles by user."""
        h = _h(seed)
        r = await client.get(
            f"https://api.figshare.com/v2/account/users/{h}/articles",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or []
        count = len(d) if isinstance(d, list) else 0
        if count == 0:
            return ModuleResult()
        url = f"https://figshare.com/authors/{h}"
        snippet = f"Figshare: {count} article(s) by '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="figshare_intel",
            title=f"Figshare: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "figshare", "value": h,
                  "url": url, "article_count": count},
        )])
    except Exception:
        return ModuleResult()

async def zenodo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Zenodo open-access research repository: search by creator name."""
        h = _h(seed)
        r = await client.get(
            f"https://zenodo.org/api/records?q=creators.name:{h}&size=5",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        hits = (d.get("hits") or {}).get("total") or 0
        if isinstance(hits, dict):
            hits = hits.get("value") or 0
        if not hits:
            return ModuleResult()
        url = f"https://zenodo.org/search?q=creators.name%3A{h}"
        snippet = f"Zenodo: {hits} record(s) by '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="zenodo_intel",
            title=f"Zenodo: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zenodo", "value": h,
                  "url": url, "hit_count": hits},
        )])
    except Exception:
        return ModuleResult()

async def loop_frontiers_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Loop Frontiers (Frontiers in Science) researcher profile."""
        h = _h(seed)
        url = f"https://loop.frontiersin.org/people/{h}/overview"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Loop", " - Loop")
        if not title or "loop" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="loop_frontiers_intel",
            title=f"Loop Frontiers: {h}",
            url=url, snippet=f"Loop/Frontiers researcher: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "loop_frontiers", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def publons_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Publons / Web of Science researcher and peer-review profile."""
        h = _h(seed)
        url = f"https://publons.com/researcher/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Publons", " - Publons")
        if not title or "publons" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="publons_intel",
            title=f"Publons: {h}",
            url=url, snippet=f"Publons/Web of Science: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "publons", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def impactstory_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """ImpactStory academic impact metrics profile."""
        h = _h(seed)
        url = f"https://profiles.impactstory.org/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | ImpactStory", " - ImpactStory")
        if not title or "impactstory" in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="impactstory_intel",
            title=f"ImpactStory: {h}",
            url=url, snippet=f"ImpactStory researcher metrics: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "impactstory", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def dimensions_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Dimensions.ai: search for researcher publications."""
        h = _h(seed)
        url = f"https://app.dimensions.ai/discover/publication?search_text={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        count_m = re.search(r'([\d,]+)\s+(?:publication|result)s?', r.text, re.I)
        if not count_m:
            return ModuleResult()
        count = count_m.group(1).replace(",", "")
        if int(count) == 0:
            return ModuleResult()
        snippet = f"Dimensions.ai: {count} publication(s) for '{h}'"
        return ModuleResult(findings=[Finding(
            kind="account", source="dimensions_intel",
            title=f"Dimensions.ai: {h}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "dimensions", "value": h,
                  "url": url, "result_count": count},
        )])
    except Exception:
        return ModuleResult()

