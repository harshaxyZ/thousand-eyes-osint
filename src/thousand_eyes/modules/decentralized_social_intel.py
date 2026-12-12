"""Alternative social platform individual arms."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult
_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
def _h(seed): return seed.split("@")[0].lower() if "@" in seed else seed.lower()
def _og(html):
    m = re.search(r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\'][^>]+|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])', html, re.I)
    return (m.group(1) or m.group(2) or '').strip() if m else ''
def _strip(title, *suffixes):
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r'$', '', title, flags=re.I).strip()
    return title

async def signal_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://signal.group/#CjQK{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Signal", " - Signal")
    if not og: return ModuleResult()
    url = f"https://signal.group/#CjQK{h}"
    return ModuleResult(findings=[Finding(kind="account", source="signal_intel", title=f"Signal: {og}", url=url, snippet=f"Signal: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"signal_intel","value":h,"url":url,"display_name":og})])

async def matrix_org_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://matrix.to/#/@{h}:matrix.org", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Matrix", " - Matrix")
    if not og: return ModuleResult()
    url = f"https://matrix.to/#/@{h}:matrix.org"
    return ModuleResult(findings=[Finding(kind="account", source="matrix_org_intel", title=f"Matrix: {og}", url=url, snippet=f"Matrix: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"matrix_org_intel","value":h,"url":url,"display_name":og})])

async def element_io_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://app.element.io/#/user/@{h}:matrix.org", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Element", " - Element")
    if not og: return ModuleResult()
    url = f"https://app.element.io/#/user/@{h}:matrix.org"
    return ModuleResult(findings=[Finding(kind="account", source="element_io_intel", title=f"Element: {og}", url=url, snippet=f"Element: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"element_io_intel","value":h,"url":url,"display_name":og})])

async def wire_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://wire.com/en/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Wire", " - Wire")
    if not og: return ModuleResult()
    url = f"https://wire.com/en/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="wire_intel", title=f"Wire: {og}", url=url, snippet=f"Wire: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"wire_intel","value":h,"url":url,"display_name":og})])

async def threema_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://threema.id/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Threema", " - Threema")
    if not og: return ModuleResult()
    url = f"https://threema.id/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="threema_intel", title=f"Threema: {og}", url=url, snippet=f"Threema: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"threema_intel","value":h,"url":url,"display_name":og})])

async def minds_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.minds.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Minds", " - Minds")
    if not og: return ModuleResult()
    url = f"https://www.minds.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="minds_intel", title=f"Minds: {og}", url=url, snippet=f"Minds: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"minds_intel","value":h,"url":url,"display_name":og})])

async def gettr_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.gettr.com/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | GETTR", " - GETTR")
    if not og: return ModuleResult()
    url = f"https://www.gettr.com/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="gettr_intel", title=f"GETTR: {og}", url=url, snippet=f"GETTR: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"gettr_intel","value":h,"url":url,"display_name":og})])

async def truth_social_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://truthsocial.com/@{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Truth Social", " - Truth Social")
    if not og: return ModuleResult()
    url = f"https://truthsocial.com/@{h}"
    return ModuleResult(findings=[Finding(kind="account", source="truth_social_intel", title=f"Truth Social: {og}", url=url, snippet=f"Truth Social: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"truth_social_intel","value":h,"url":url,"display_name":og})])

async def rumble_profile_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://rumble.com/c/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Rumble", " - Rumble")
    if not og: return ModuleResult()
    url = f"https://rumble.com/c/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="rumble_profile_intel", title=f"Rumble: {og}", url=url, snippet=f"Rumble: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"rumble_profile_intel","value":h,"url":url,"display_name":og})])

async def clouthub_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://clouthub.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | CloutHub", " - CloutHub")
    if not og: return ModuleResult()
    url = f"https://clouthub.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="clouthub_intel", title=f"CloutHub: {og}", url=url, snippet=f"CloutHub: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"clouthub_intel","value":h,"url":url,"display_name":og})])

async def spreely_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.spreely.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Spreely", " - Spreely")
    if not og: return ModuleResult()
    url = f"https://www.spreely.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="spreely_intel", title=f"Spreely: {og}", url=url, snippet=f"Spreely: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"spreely_intel","value":h,"url":url,"display_name":og})])

async def franksocial_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://franksocial.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Frank Social", " - Frank Social")
    if not og: return ModuleResult()
    url = f"https://franksocial.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="franksocial_intel", title=f"Frank Social: {og}", url=url, snippet=f"Frank Social: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"franksocial_intel","value":h,"url":url,"display_name":og})])

async def mewe_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://mewe.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | MeWe", " - MeWe")
    if not og: return ModuleResult()
    url = f"https://mewe.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="mewe_intel", title=f"MeWe: {og}", url=url, snippet=f"MeWe: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"mewe_intel","value":h,"url":url,"display_name":og})])

async def gab_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://gab.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Gab", " - Gab")
    if not og: return ModuleResult()
    url = f"https://gab.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="gab_intel", title=f"Gab: {og}", url=url, snippet=f"Gab: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"gab_intel","value":h,"url":url,"display_name":og})])

async def parler_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://parler.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Parler", " - Parler")
    if not og: return ModuleResult()
    url = f"https://parler.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="parler_intel", title=f"Parler: {og}", url=url, snippet=f"Parler: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"parler_intel","value":h,"url":url,"display_name":og})])
