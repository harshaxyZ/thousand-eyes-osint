"""Medical, healthcare, and wellness professional platform arms."""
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


async def healthgrades_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.healthgrades.com/providers/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Healthgrades", " - Healthgrades")
    if not og: return ModuleResult()
    url = f"https://www.healthgrades.com/providers/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="healthgrades_intel", title=f"Healthgrades: {og}", url=url, snippet=f"Healthgrades: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"healthgrades_intel","value":h,"url":url,"display_name":og})])

async def zocdoc_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.zocdoc.com/doctor/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Zocdoc", " - Zocdoc")
    if not og: return ModuleResult()
    url = f"https://www.zocdoc.com/doctor/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="zocdoc_intel", title=f"Zocdoc: {og}", url=url, snippet=f"Zocdoc: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"zocdoc_intel","value":h,"url":url,"display_name":og})])

async def doximity_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.doximity.com/pub/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Doximity", " - Doximity")
    if not og: return ModuleResult()
    url = f"https://www.doximity.com/pub/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="doximity_intel", title=f"Doximity: {og}", url=url, snippet=f"Doximity: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"doximity_intel","value":h,"url":url,"display_name":og})])

async def ratemds_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.ratemds.com/doctor-ratings/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | RateMDs", " - RateMDs")
    if not og: return ModuleResult()
    url = f"https://www.ratemds.com/doctor-ratings/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="ratemds_intel", title=f"RateMDs: {og}", url=url, snippet=f"RateMDs: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"ratemds_intel","value":h,"url":url,"display_name":og})])

async def vitals_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.vitals.com/doctors/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Vitals.com", " - Vitals.com")
    if not og: return ModuleResult()
    url = f"https://www.vitals.com/doctors/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="vitals_intel", title=f"Vitals.com: {og}", url=url, snippet=f"Vitals.com: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"vitals_intel","value":h,"url":url,"display_name":og})])

async def webmd_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://doctor.webmd.com/doctor/detail?npi={h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | WebMD", " - WebMD")
    if not og: return ModuleResult()
    url = f"https://doctor.webmd.com/doctor/detail?npi={h}"
    return ModuleResult(findings=[Finding(kind="account", source="webmd_intel", title=f"WebMD: {og}", url=url, snippet=f"WebMD: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"webmd_intel","value":h,"url":url,"display_name":og})])

async def patients_like_me_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.patientslikeme.com/members/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | PatientsLikeMe", " - PatientsLikeMe")
    if not og: return ModuleResult()
    url = f"https://www.patientslikeme.com/members/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="patients_like_me_intel", title=f"PatientsLikeMe: {og}", url=url, snippet=f"PatientsLikeMe: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"patients_like_me_intel","value":h,"url":url,"display_name":og})])

async def iherb_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.iherb.com/review/contributor/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | iHerb", " - iHerb")
    if not og: return ModuleResult()
    url = f"https://www.iherb.com/review/contributor/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="iherb_intel", title=f"iHerb: {og}", url=url, snippet=f"iHerb: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"iherb_intel","value":h,"url":url,"display_name":og})])

async def examine_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://examine.com/contributors/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Examine", " - Examine")
    if not og: return ModuleResult()
    url = f"https://examine.com/contributors/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="examine_intel", title=f"Examine: {og}", url=url, snippet=f"Examine: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"examine_intel","value":h,"url":url,"display_name":og})])

async def practo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.practo.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Practo", " - Practo")
    if not og: return ModuleResult()
    url = f"https://www.practo.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="practo_intel", title=f"Practo: {og}", url=url, snippet=f"Practo: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"practo_intel","value":h,"url":url,"display_name":og})])

async def medscape_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.medscape.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Medscape", " - Medscape")
    if not og: return ModuleResult()
    url = f"https://www.medscape.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="medscape_intel", title=f"Medscape: {og}", url=url, snippet=f"Medscape: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"medscape_intel","value":h,"url":url,"display_name":og})])

async def allnurses_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://allnurses.com/members/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | allnurses", " - allnurses")
    if not og: return ModuleResult()
    url = f"https://allnurses.com/members/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="allnurses_intel", title=f"allnurses: {og}", url=url, snippet=f"allnurses: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"allnurses_intel","value":h,"url":url,"display_name":og})])

async def pharmacy_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.pharmacytimes.com/contributor/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Pharmacy Times", " - Pharmacy Times")
    if not og: return ModuleResult()
    url = f"https://www.pharmacytimes.com/contributor/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="pharmacy_intel", title=f"Pharmacy Times: {og}", url=url, snippet=f"Pharmacy Times: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"pharmacy_intel","value":h,"url":url,"display_name":og})])