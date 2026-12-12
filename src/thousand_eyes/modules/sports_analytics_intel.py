"""Sports statistics, analytics, and reference platform arms."""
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


async def fivethirtyeight_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://fivethirtyeight.com/contributors/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | FiveThirtyEight", " - FiveThirtyEight")
    if not og: return ModuleResult()
    url = f"https://fivethirtyeight.com/contributors/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="fivethirtyeight_intel", title=f"FiveThirtyEight: {og}", url=url, snippet=f"FiveThirtyEight: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"fivethirtyeight_intel","value":h,"url":url,"display_name":og})])

async def the_athletic_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://theathletic.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | The Athletic", " - The Athletic")
    if not og: return ModuleResult()
    url = f"https://theathletic.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="the_athletic_intel", title=f"The Athletic: {og}", url=url, snippet=f"The Athletic: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"the_athletic_intel","value":h,"url":url,"display_name":og})])

async def bleacher_report_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://bleacherreport.com/users/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Bleacher Report", " - Bleacher Report")
    if not og: return ModuleResult()
    url = f"https://bleacherreport.com/users/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="bleacher_report_intel", title=f"Bleacher Report: {og}", url=url, snippet=f"Bleacher Report: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"bleacher_report_intel","value":h,"url":url,"display_name":og})])

async def sports_reference_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.sports-reference.com/friv/whois.shtml?who={h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Sports Reference", " - Sports Reference")
    if not og: return ModuleResult()
    url = f"https://www.sports-reference.com/friv/whois.shtml?who={h}"
    return ModuleResult(findings=[Finding(kind="account", source="sports_reference_intel", title=f"Sports Reference: {og}", url=url, snippet=f"Sports Reference: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"sports_reference_intel","value":h,"url":url,"display_name":og})])

async def basketball_ref_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.basketball-reference.com/friv/whois.shtml?who={h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Basketball Reference", " - Basketball Reference")
    if not og: return ModuleResult()
    url = f"https://www.basketball-reference.com/friv/whois.shtml?who={h}"
    return ModuleResult(findings=[Finding(kind="account", source="basketball_ref_intel", title=f"Basketball Reference: {og}", url=url, snippet=f"Basketball Reference: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"basketball_ref_intel","value":h,"url":url,"display_name":og})])

async def pro_football_ref_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.pro-football-reference.com/friv/whois.shtml?who={h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Pro Football Reference", " - Pro Football Reference")
    if not og: return ModuleResult()
    url = f"https://www.pro-football-reference.com/friv/whois.shtml?who={h}"
    return ModuleResult(findings=[Finding(kind="account", source="pro_football_ref_intel", title=f"Pro Football Reference: {og}", url=url, snippet=f"Pro Football Reference: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"pro_football_ref_intel","value":h,"url":url,"display_name":og})])

async def baseball_ref_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.baseball-reference.com/friv/whois.shtml?who={h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Baseball Reference", " - Baseball Reference")
    if not og: return ModuleResult()
    url = f"https://www.baseball-reference.com/friv/whois.shtml?who={h}"
    return ModuleResult(findings=[Finding(kind="account", source="baseball_ref_intel", title=f"Baseball Reference: {og}", url=url, snippet=f"Baseball Reference: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"baseball_ref_intel","value":h,"url":url,"display_name":og})])

async def hockey_ref_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.hockey-reference.com/friv/whois.shtml?who={h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Hockey Reference", " - Hockey Reference")
    if not og: return ModuleResult()
    url = f"https://www.hockey-reference.com/friv/whois.shtml?who={h}"
    return ModuleResult(findings=[Finding(kind="account", source="hockey_ref_intel", title=f"Hockey Reference: {og}", url=url, snippet=f"Hockey Reference: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"hockey_ref_intel","value":h,"url":url,"display_name":og})])

async def fbref_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://fbref.com/friv/whois.shtml?who={h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | FBref", " - FBref")
    if not og: return ModuleResult()
    url = f"https://fbref.com/friv/whois.shtml?who={h}"
    return ModuleResult(findings=[Finding(kind="account", source="fbref_intel", title=f"FBref: {og}", url=url, snippet=f"FBref: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"fbref_intel","value":h,"url":url,"display_name":og})])

async def understat_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://understat.com/player/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Understat", " - Understat")
    if not og: return ModuleResult()
    url = f"https://understat.com/player/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="understat_intel", title=f"Understat: {og}", url=url, snippet=f"Understat: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"understat_intel","value":h,"url":url,"display_name":og})])

async def sofascore_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.sofascore.com/player/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | SofaScore", " - SofaScore")
    if not og: return ModuleResult()
    url = f"https://www.sofascore.com/player/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="sofascore_intel", title=f"SofaScore: {og}", url=url, snippet=f"SofaScore: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"sofascore_intel","value":h,"url":url,"display_name":og})])

async def whoscored_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.whoscored.com/Players/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | WhoScored", " - WhoScored")
    if not og: return ModuleResult()
    url = f"https://www.whoscored.com/Players/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="whoscored_intel", title=f"WhoScored: {og}", url=url, snippet=f"WhoScored: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"whoscored_intel","value":h,"url":url,"display_name":og})])

async def transfermarkt_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.transfermarkt.com/{h}/profil/spieler/1", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Transfermarkt", " - Transfermarkt")
    if not og: return ModuleResult()
    url = f"https://www.transfermarkt.com/{h}/profil/spieler/1"
    return ModuleResult(findings=[Finding(kind="account", source="transfermarkt_intel", title=f"Transfermarkt: {og}", url=url, snippet=f"Transfermarkt: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"transfermarkt_intel","value":h,"url":url,"display_name":og})])