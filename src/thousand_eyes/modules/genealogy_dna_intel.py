"""Genealogy, ancestry, DNA, and family history research platform arms."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult
_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
def _h(seed): return seed.split("@")[0].lower() if "@" in seed else seed.lower()
def _og(html):
    m = re.search(r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])', html, re.I)
    return (m.group(1) or m.group(2) or "").strip() if m else ""
def _strip(title, *suffixes):
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title

async def ancestry_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.ancestry.com/member-signin/username/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Ancestry", " - Ancestry", " on Ancestry")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="ancestry_intel", title=f"Ancestry: {og}", url=url, snippet=f"Ancestry: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"ancestry_intel","value":h,"url":url,"display_name":og})])

async def findagrave_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.findagrave.com/user/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Find A Grave", " | Find A Grave", " on Find A Grave")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="findagrave_intel", title=f"Find A Grave: {og}", url=url, snippet=f"Find A Grave contributor: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"findagrave_intel","value":h,"url":url,"display_name":og})])

async def wikitree_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.wikitree.com/wiki/Special:SearchPerson?SurnameLM={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - WikiTree", " | WikiTree", " on WikiTree")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="wikitree_intel", title=f"WikiTree: {og}", url=url, snippet=f"WikiTree genealogist: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"wikitree_intel","value":h,"url":url,"display_name":og})])

async def familysearch_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.familysearch.org/en/tree/person/details/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - FamilySearch", " | FamilySearch", " on FamilySearch")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="familysearch_intel", title=f"FamilySearch: {og}", url=url, snippet=f"FamilySearch profile: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"familysearch_intel","value":h,"url":url,"display_name":og})])

async def geni_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.geni.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Geni", " | Geni", " on Geni")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="geni_intel", title=f"Geni: {og}", url=url, snippet=f"Geni family tree: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"geni_intel","value":h,"url":url,"display_name":og})])

async def myheritage_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.myheritage.com/member-{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - MyHeritage", " | MyHeritage", " on MyHeritage")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="myheritage_intel", title=f"MyHeritage: {og}", url=url, snippet=f"MyHeritage genealogy: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"myheritage_intel","value":h,"url":url,"display_name":og})])

async def werelate_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.werelate.org/wiki/User:{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - WeRelate", " | WeRelate", " on WeRelate")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="werelate_intel", title=f"WeRelate: {og}", url=url, snippet=f"WeRelate genealogy wiki: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"werelate_intel","value":h,"url":url,"display_name":og})])

async def billiongraves_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://billiongraves.com/contributor/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - BillionGraves", " | BillionGraves", " on BillionGraves")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="billiongraves_intel", title=f"BillionGraves: {og}", url=url, snippet=f"BillionGraves volunteer: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"billiongraves_intel","value":h,"url":url,"display_name":og})])

async def geneanet_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://gw.geneanet.org/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Geneanet", " | Geneanet", " on Geneanet")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="geneanet_intel", title=f"Geneanet: {og}", url=url, snippet=f"Geneanet family tree: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"geneanet_intel","value":h,"url":url,"display_name":og})])

async def gramps_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://gramps-project.org/wiki/index.php/User:{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Gramps", " | Gramps", " on Gramps")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="gramps_intel", title=f"Gramps: {og}", url=url, snippet=f"Gramps genealogy wiki: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"gramps_intel","value":h,"url":url,"display_name":og})])

async def chronicling_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://chroniclingamerica.loc.gov/contributor/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Chronicling America", " - Chronicling America")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="chronicling_intel", title=f"Chronicling America: {og}", url=url, snippet=f"Chronicling America contributor: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"chronicling_intel","value":h,"url":url,"display_name":og})])

async def fold3_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.fold3.com/member/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Fold3", " | Fold3", " on Fold3")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="fold3_intel", title=f"Fold3: {og}", url=url, snippet=f"Fold3 military records: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"fold3_intel","value":h,"url":url,"display_name":og})])

async def newspapers_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.newspapers.com/contributor/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Newspapers.com", " | Newspapers.com", " on Newspapers.com")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="newspapers_intel", title=f"Newspapers.com: {og}", url=url, snippet=f"Newspapers.com contributor: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"newspapers_intel","value":h,"url":url,"display_name":og})])

async def archives_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.archives.com/member/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Archives.com", " | Archives.com", " on Archives.com")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="archives_intel", title=f"Archives.com: {og}", url=url, snippet=f"Archives.com profile: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"archives_intel","value":h,"url":url,"display_name":og})])

async def familyecho_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.familyecho.com/@{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Family Echo", " | Family Echo", " on Family Echo")
    if not og: return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="familyecho_intel", title=f"Family Echo: {og}", url=url, snippet=f"Family Echo tree: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"familyecho_intel","value":h,"url":url,"display_name":og})])
