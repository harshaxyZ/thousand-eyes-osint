"""Fashion, beauty, and style platform arms."""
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

async def lookbook_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://lookbook.nu/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Lookbook", " - Lookbook")
    if not og: return ModuleResult()
    url = f"https://lookbook.nu/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="lookbook_intel", title=f"Lookbook: {og}", url=url, snippet=f"Lookbook: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"lookbook_intel","value":h,"url":url,"display_name":og})])

async def chicisimo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://chicisimo.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Chicisimo", " - Chicisimo")
    if not og: return ModuleResult()
    url = f"https://chicisimo.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="chicisimo_intel", title=f"Chicisimo: {og}", url=url, snippet=f"Chicisimo: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"chicisimo_intel","value":h,"url":url,"display_name":og})])

async def fashionista_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://fashionista.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Fashionista", " - Fashionista")
    if not og: return ModuleResult()
    url = f"https://fashionista.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="fashionista_intel", title=f"Fashionista: {og}", url=url, snippet=f"Fashionista: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"fashionista_intel","value":h,"url":url,"display_name":og})])

async def vogue_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.vogue.com/contributor/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Vogue", " - Vogue")
    if not og: return ModuleResult()
    url = f"https://www.vogue.com/contributor/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="vogue_intel", title=f"Vogue: {og}", url=url, snippet=f"Vogue: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"vogue_intel","value":h,"url":url,"display_name":og})])

async def harpers_bazaar_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.harpersbazaar.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Harper's Bazaar", " - Harper's Bazaar")
    if not og: return ModuleResult()
    url = f"https://www.harpersbazaar.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="harpers_bazaar_intel", title=f"Harper's Bazaar: {og}", url=url, snippet=f"Harper's Bazaar: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"harpers_bazaar_intel","value":h,"url":url,"display_name":og})])

async def elle_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.elle.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | ELLE", " - ELLE")
    if not og: return ModuleResult()
    url = f"https://www.elle.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="elle_intel", title=f"ELLE: {og}", url=url, snippet=f"ELLE: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"elle_intel","value":h,"url":url,"display_name":og})])

async def refinery29_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.refinery29.com/en-us/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Refinery29", " - Refinery29")
    if not og: return ModuleResult()
    url = f"https://www.refinery29.com/en-us/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="refinery29_intel", title=f"Refinery29: {og}", url=url, snippet=f"Refinery29: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"refinery29_intel","value":h,"url":url,"display_name":og})])

async def net_a_porter_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.net-a-porter.com/en-us/editorial/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Net-A-Porter", " - Net-A-Porter")
    if not og: return ModuleResult()
    url = f"https://www.net-a-porter.com/en-us/editorial/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="net_a_porter_intel", title=f"Net-A-Porter: {og}", url=url, snippet=f"Net-A-Porter: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"net_a_porter_intel","value":h,"url":url,"display_name":og})])

async def hypebeast_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://hypebeast.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Hypebeast", " - Hypebeast")
    if not og: return ModuleResult()
    url = f"https://hypebeast.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="hypebeast_intel", title=f"Hypebeast: {og}", url=url, snippet=f"Hypebeast: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"hypebeast_intel","value":h,"url":url,"display_name":og})])

async def hypebae_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://hypebae.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Hypebae", " - Hypebae")
    if not og: return ModuleResult()
    url = f"https://hypebae.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="hypebae_intel", title=f"Hypebae: {og}", url=url, snippet=f"Hypebae: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"hypebae_intel","value":h,"url":url,"display_name":og})])

async def highsnobiety_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.highsnobiety.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Highsnobiety", " - Highsnobiety")
    if not og: return ModuleResult()
    url = f"https://www.highsnobiety.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="highsnobiety_intel", title=f"Highsnobiety: {og}", url=url, snippet=f"Highsnobiety: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"highsnobiety_intel","value":h,"url":url,"display_name":og})])

async def complex_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.complex.com/tag/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Complex", " - Complex")
    if not og: return ModuleResult()
    url = f"https://www.complex.com/tag/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="complex_intel", title=f"Complex: {og}", url=url, snippet=f"Complex: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"complex_intel","value":h,"url":url,"display_name":og})])

async def depop_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.depop.com/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Depop", " - Depop")
    if not og: return ModuleResult()
    url = f"https://www.depop.com/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="depop_intel", title=f"Depop: {og}", url=url, snippet=f"Depop: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"depop_intel","value":h,"url":url,"display_name":og})])

async def poshmark_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://poshmark.com/closet/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Poshmark", " - Poshmark")
    if not og: return ModuleResult()
    url = f"https://poshmark.com/closet/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="poshmark_intel", title=f"Poshmark: {og}", url=url, snippet=f"Poshmark: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"poshmark_intel","value":h,"url":url,"display_name":og})])

async def thredup_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.thredup.com/{h}/shop", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | thredUP", " - thredUP")
    if not og: return ModuleResult()
    url = f"https://www.thredup.com/{h}/shop"
    return ModuleResult(findings=[Finding(kind="account", source="thredup_intel", title=f"thredUP: {og}", url=url, snippet=f"thredUP: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"thredup_intel","value":h,"url":url,"display_name":og})])
