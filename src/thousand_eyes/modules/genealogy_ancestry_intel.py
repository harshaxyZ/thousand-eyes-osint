"""Genealogy and ancestry intelligence — 15 arms across family history platforms.

Public genealogy databases and archives (all keyless, passive lookups):

  1. Ancestry.com — largest commercial genealogy site; public search results
  2. FindAGrave — memorial / cemetery records
  3. FamilySearch — LDS / Mormon open genealogy archive (largest free tree)
  4. Geni.com — collaborative world family tree
  5. WikiTree — free genealogy collaborative
  6. MyHeritage — family tree search (European + global)
  7. WeRelate — wiki-based genealogy
  8. Fold3 — military records (US & international)
  9. Newspapers.com — historical newspapers, obituaries
 10. Archives.gov — National Archives search
 11. Chronicling America (LoC) — historical US newspapers JSON API
 12. Gramps — open-source genealogy community forum
 13. IrishGenealogy.ie — Irish civil birth/marriage/death records
 14. Geneanet — French/European genealogy platform
 15. RootsWeb — surname index (oldest genealogy community, now part of Ancestry)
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
        html,
        re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. Ancestry.com
# ---------------------------------------------------------------------------

async def ancestry_intel(client: Client, seed: str) -> ModuleResult:
    """Ancestry.com public name search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="ancestry_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://www.ancestry.com/search/?name={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Ancestry®", " - Ancestry", " | Ancestry")
            if title and h.lower() not in title.lower()[:6]:
                findings.append(Finding(
                    kind="account", source="ancestry_intel",
                    title="Ancestry.com: " + title,
                    url=url,
                    snippet="Ancestry search result: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "ancestry"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 2. FindAGrave
# ---------------------------------------------------------------------------

async def findagrave_intel(client: Client, seed: str) -> ModuleResult:
    """FindAGrave memorial search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="findagrave_intel: no seed")
    findings: list[Finding] = []
    try:
        url = (
            "https://www.findagrave.com/memorial/search"
            f"?firstname=&lastname={h}&memorialid=&linkedtoname=&daterange="
            "&deathyear=&deathyearEnd=&memorialtype=&country=&state=&county="
            "&city=&location=&requestedPageSize=10&gcmsId=&elf=1"
        )
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Find A Grave", " | Find A Grave")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="findagrave_intel",
                    title="FindAGrave: " + title,
                    url=url,
                    snippet="FindAGrave memorial search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "findagrave"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 3. FamilySearch
# ---------------------------------------------------------------------------

async def familysearch_intel(client: Client, seed: str) -> ModuleResult:
    """FamilySearch.org public family tree search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="familysearch_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://www.familysearch.org/search/record/results?q.surname={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - FamilySearch", " | FamilySearch")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="familysearch_intel",
                    title="FamilySearch: " + title,
                    url=url,
                    snippet="FamilySearch surname results: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "familysearch"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 4. Geni.com
# ---------------------------------------------------------------------------

async def geni_intel(client: Client, seed: str) -> ModuleResult:
    """Geni.com world family tree people search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="geni_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://www.geni.com/people/search?search_type=people&search_text={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Geni", " | Geni")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="geni_intel",
                    title="Geni.com: " + title,
                    url=url,
                    snippet="Geni people search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "geni"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 5. WikiTree
# ---------------------------------------------------------------------------

async def wikitree_intel(client: Client, seed: str) -> ModuleResult:
    """WikiTree genealogy collaborative person search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="wikitree_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://www.wikitree.com/index.php?title=Special:SearchPerson&query={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - WikiTree", " | WikiTree")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="wikitree_intel",
                    title="WikiTree: " + title,
                    url=url,
                    snippet="WikiTree person search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "wikitree"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 6. MyHeritage
# ---------------------------------------------------------------------------

async def myheritage_intel(client: Client, seed: str) -> ModuleResult:
    """MyHeritage public family tree search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="myheritage_intel: no seed")
    findings: list[Finding] = []
    try:
        url = (
            "https://www.myheritage.com/research/collection-10175/"
            f"myheritage-family-trees?s=1&dpn={h}"
        )
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - MyHeritage", " | MyHeritage")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="myheritage_intel",
                    title="MyHeritage: " + title,
                    url=url,
                    snippet="MyHeritage family tree search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "myheritage"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 7. WeRelate
# ---------------------------------------------------------------------------

async def werelate_intel(client: Client, seed: str) -> ModuleResult:
    """WeRelate.org wiki-based genealogy person search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="werelate_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://www.werelate.org/wiki/Special:Search?query={h}&namespace=Person"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - WeRelate.org", " | WeRelate.org", " - WeRelate", " | WeRelate")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="werelate_intel",
                    title="WeRelate: " + title,
                    url=url,
                    snippet="WeRelate person search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "werelate"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 8. Fold3 (military records)
# ---------------------------------------------------------------------------

async def fold3_intel(client: Client, seed: str) -> ModuleResult:
    """Fold3 military records search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="fold3_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://www.fold3.com/page/search/?kw={h}&cat=military"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Fold3", " | Fold3")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="fold3_intel",
                    title="Fold3 military: " + title,
                    url=url,
                    snippet="Fold3 military records search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "fold3"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 9. Newspapers.com
# ---------------------------------------------------------------------------

async def newspapers_com_intel(client: Client, seed: str) -> ModuleResult:
    """Newspapers.com historical archive and obituary search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="newspapers_com_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://www.newspapers.com/search/#query={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Newspapers.com", " | Newspapers.com")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="newspapers_com_intel",
                    title="Newspapers.com: " + title,
                    url=url,
                    snippet="Newspapers.com archive search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "newspapers_com"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 10. Archives.gov (National Archives)
# ---------------------------------------------------------------------------

async def archives_gov_intel(client: Client, seed: str) -> ModuleResult:
    """National Archives catalog search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="archives_gov_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://catalog.archives.gov/search?q={h}&searchType=advanced"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | National Archives", " - National Archives")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="archives_gov_intel",
                    title="National Archives: " + title,
                    url=url,
                    snippet="NARA catalog search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "archives_gov"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 11. Chronicling America (Library of Congress) — JSON API
# ---------------------------------------------------------------------------

async def chronicling_america_intel(client: Client, seed: str) -> ModuleResult:
    """Library of Congress Chronicling America historical newspaper JSON API."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="chronicling_america_intel: no seed")
    findings: list[Finding] = []
    try:
        url = (
            f"https://chroniclingamerica.loc.gov/search/pages/results/"
            f"?andtext={h}&rows=1&format=json"
        )
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            try:
                data = r.json()
                total = data.get("totalItems", 0)
                if isinstance(total, int) and total > 0:
                    findings.append(Finding(
                        kind="account", source="chronicling_america_intel",
                        title=f"Chronicling America: {total} newspaper mentions of '{h}'",
                        url=f"https://chroniclingamerica.loc.gov/search/pages/results/?andtext={h}",
                        snippet=f"Library of Congress historical newspapers: {total} pages mention '{h}'",
                        evidence="public_record", tier=2,
                        data={"class": "account", "platform": "chronicling_america", "total": total},
                    ))
            except Exception:
                pass
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 12. Gramps genealogy community forum
# ---------------------------------------------------------------------------

async def gramps_intel(client: Client, seed: str) -> ModuleResult:
    """Gramps open-source genealogy Discourse community search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="gramps_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://gramps.discourse.group/search?q={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Gramps", " | Gramps")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="gramps_intel",
                    title="Gramps community: " + title,
                    url=url,
                    snippet="Gramps genealogy forum search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "gramps"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 13. IrishGenealogy.ie
# ---------------------------------------------------------------------------

async def irishgenealogy_intel(client: Client, seed: str) -> ModuleResult:
    """IrishGenealogy.ie civil birth/marriage/death records search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="irishgenealogy_intel: no seed")
    findings: list[Finding] = []
    try:
        url = (
            "https://www.irishgenealogy.ie/en/civil-records/search-the-records/"
            f"?GivenName=&Surname={h}"
        )
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - IrishGenealogy.ie", " | IrishGenealogy.ie",
                           " - Irish Genealogy", " | Irish Genealogy")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="irishgenealogy_intel",
                    title="IrishGenealogy.ie: " + title,
                    url=url,
                    snippet="Irish civil records search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "irishgenealogy"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 14. Geneanet
# ---------------------------------------------------------------------------

async def geneanet_intel(client: Client, seed: str) -> ModuleResult:
    """Geneanet French/European genealogy platform search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="geneanet_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://en.geneanet.org/search/?name={h}&search_type=ps"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - Geneanet", " | Geneanet")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="geneanet_intel",
                    title="Geneanet: " + title,
                    url=url,
                    snippet="Geneanet genealogy search: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "geneanet"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 15. RootsWeb
# ---------------------------------------------------------------------------

async def rootsweb_intel(client: Client, seed: str) -> ModuleResult:
    """RootsWeb surname index (Ancestry genealogy community)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="rootsweb_intel: no seed")
    findings: list[Finding] = []
    try:
        url = f"https://searches.rootsweb.com/cgi-bin/Genea/surname.sh?surname={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " - RootsWeb", " | RootsWeb")
            # RootsWeb may not have og:title; fall back to <title>
            if not title:
                tm = re.search(r"<title[^>]*>([^<]{4,100})</title>", r.text, re.I)
                if tm:
                    title = _strip(tm.group(1).strip(), " - RootsWeb", " | RootsWeb")
            if title and len(title) > 4:
                findings.append(Finding(
                    kind="account", source="rootsweb_intel",
                    title="RootsWeb: " + title,
                    url=url,
                    snippet="RootsWeb surname index: " + title[:120],
                    evidence="public_record", tier=2,
                    data={"class": "account", "platform": "rootsweb"},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)
