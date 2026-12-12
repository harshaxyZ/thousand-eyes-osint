"""Home design, DIY, and 3D printing platform arms."""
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

async def houzz_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.houzz.com/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Houzz", " - Houzz")
    if not og: return ModuleResult()
    url = f"https://www.houzz.com/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="houzz_intel", title=f"Houzz: {og}", url=url, snippet=f"Houzz: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"houzz_intel","value":h,"url":url,"display_name":og})])

async def pinterest_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.pinterest.com/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Pinterest", " - Pinterest")
    if not og: return ModuleResult()
    url = f"https://www.pinterest.com/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="pinterest_deep_intel", title=f"Pinterest: {og}", url=url, snippet=f"Pinterest: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"pinterest_deep_intel","value":h,"url":url,"display_name":og})])

async def apartment_therapy_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.apartmenttherapy.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Apartment Therapy", " - Apartment Therapy")
    if not og: return ModuleResult()
    url = f"https://www.apartmenttherapy.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="apartment_therapy_intel", title=f"Apartment Therapy: {og}", url=url, snippet=f"Apartment Therapy: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"apartment_therapy_intel","value":h,"url":url,"display_name":og})])

async def architectural_digest_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.architecturaldigest.com/contributor/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Architectural Digest", " - Architectural Digest")
    if not og: return ModuleResult()
    url = f"https://www.architecturaldigest.com/contributor/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="architectural_digest_intel", title=f"Architectural Digest: {og}", url=url, snippet=f"Architectural Digest: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"architectural_digest_intel","value":h,"url":url,"display_name":og})])

async def dwell_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.dwell.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Dwell", " - Dwell")
    if not og: return ModuleResult()
    url = f"https://www.dwell.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="dwell_intel", title=f"Dwell: {og}", url=url, snippet=f"Dwell: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"dwell_intel","value":h,"url":url,"display_name":og})])

async def design_milk_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://design-milk.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Design Milk", " - Design Milk")
    if not og: return ModuleResult()
    url = f"https://design-milk.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="design_milk_intel", title=f"Design Milk: {og}", url=url, snippet=f"Design Milk: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"design_milk_intel","value":h,"url":url,"display_name":og})])

async def dezeen_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.dezeen.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Dezeen", " - Dezeen")
    if not og: return ModuleResult()
    url = f"https://www.dezeen.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="dezeen_intel", title=f"Dezeen: {og}", url=url, snippet=f"Dezeen: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"dezeen_intel","value":h,"url":url,"display_name":og})])

async def archdaily_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.archdaily.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | ArchDaily", " - ArchDaily")
    if not og: return ModuleResult()
    url = f"https://www.archdaily.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="archdaily_intel", title=f"ArchDaily: {og}", url=url, snippet=f"ArchDaily: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"archdaily_intel","value":h,"url":url,"display_name":og})])

async def freshome_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://freshome.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Freshome", " - Freshome")
    if not og: return ModuleResult()
    url = f"https://freshome.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="freshome_intel", title=f"Freshome: {og}", url=url, snippet=f"Freshome: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"freshome_intel","value":h,"url":url,"display_name":og})])

async def instructables_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.instructables.com/member/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Instructables", " - Instructables")
    if not og: return ModuleResult()
    url = f"https://www.instructables.com/member/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="instructables_intel", title=f"Instructables: {og}", url=url, snippet=f"Instructables: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"instructables_intel","value":h,"url":url,"display_name":og})])

async def hackaday_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://hackaday.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Hackaday", " - Hackaday")
    if not og: return ModuleResult()
    url = f"https://hackaday.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="hackaday_intel", title=f"Hackaday: {og}", url=url, snippet=f"Hackaday: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"hackaday_intel","value":h,"url":url,"display_name":og})])

async def adafruit_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://learn.adafruit.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Adafruit", " - Adafruit")
    if not og: return ModuleResult()
    url = f"https://learn.adafruit.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="adafruit_intel", title=f"Adafruit: {og}", url=url, snippet=f"Adafruit: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"adafruit_intel","value":h,"url":url,"display_name":og})])

async def thingiverse_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.thingiverse.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Thingiverse", " - Thingiverse")
    if not og: return ModuleResult()
    url = f"https://www.thingiverse.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="thingiverse_intel", title=f"Thingiverse: {og}", url=url, snippet=f"Thingiverse: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"thingiverse_intel","value":h,"url":url,"display_name":og})])

async def printables_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.printables.com/@{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Printables", " - Printables")
    if not og: return ModuleResult()
    url = f"https://www.printables.com/@{h}"
    return ModuleResult(findings=[Finding(kind="account", source="printables_intel", title=f"Printables: {og}", url=url, snippet=f"Printables: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"printables_intel","value":h,"url":url,"display_name":og})])

async def cults3d_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://cults3d.com/en/users/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Cults3D", " - Cults3D")
    if not og: return ModuleResult()
    url = f"https://cults3d.com/en/users/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="cults3d_intel", title=f"Cults3D: {og}", url=url, snippet=f"Cults3D: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"cults3d_intel","value":h,"url":url,"display_name":og})])
