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


async def researchgate_intel(client: Client, seed: str) -> ModuleResult:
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


async def mendeley_intel(client: Client, seed: str) -> ModuleResult:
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


async def semantic_scholar_deep(client: Client, seed: str) -> ModuleResult:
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


async def arxiv_author_intel(client: Client, seed: str) -> ModuleResult:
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


async def pubmed_author_intel(client: Client, seed: str) -> ModuleResult:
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


async def ieee_xplore_intel(client: Client, seed: str) -> ModuleResult:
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
