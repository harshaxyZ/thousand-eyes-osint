"""Tech media, news journalism, and developer blog arms."""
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

async def techcrunch_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://techcrunch.com/author/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | TechCrunch", " - TechCrunch")
    if not og: return ModuleResult()
    url = f"https://techcrunch.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="techcrunch_intel", title=f"TechCrunch: {og}", url=url, snippet=f"TechCrunch: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "techcrunch", "value": h, "url": url, "display_name": og})])

async def the_verge_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://www.theverge.com/authors/{h}", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | The Verge", " - The Verge")
    if not og: return ModuleResult()
    url = f"https://www.theverge.com/authors/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="the_verge_intel", title=f"The Verge: {og}", url=url, snippet=f"The Verge: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "the_verge", "value": h, "url": url, "display_name": og})])

async def wired_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://www.wired.com/author/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | WIRED", " - WIRED")
    if not og: return ModuleResult()
    url = f"https://www.wired.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="wired_intel", title=f"WIRED: {og}", url=url, snippet=f"WIRED: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "wired", "value": h, "url": url, "display_name": og})])

async def ars_technica_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://arstechnica.com/author/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Ars Technica", " - Ars Technica")
    if not og: return ModuleResult()
    url = f"https://arstechnica.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="ars_technica_intel", title=f"Ars Technica: {og}", url=url, snippet=f"Ars Technica: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "ars_technica", "value": h, "url": url, "display_name": og})])

async def engadget_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://www.engadget.com/author/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Engadget", " - Engadget")
    if not og: return ModuleResult()
    url = f"https://www.engadget.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="engadget_intel", title=f"Engadget: {og}", url=url, snippet=f"Engadget: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "engadget", "value": h, "url": url, "display_name": og})])

async def gizmodo_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://gizmodo.com/author/{h}", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Gizmodo", " - Gizmodo")
    if not og: return ModuleResult()
    url = f"https://gizmodo.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="gizmodo_intel", title=f"Gizmodo: {og}", url=url, snippet=f"Gizmodo: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "gizmodo", "value": h, "url": url, "display_name": og})])

async def mit_tech_review_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://www.technologyreview.com/author/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | MIT Technology Review", " - MIT Technology Review")
    if not og: return ModuleResult()
    url = f"https://www.technologyreview.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="mit_tech_review_intel", title=f"MIT Tech Review: {og}", url=url, snippet=f"MIT Tech Review: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "mit_tech_review", "value": h, "url": url, "display_name": og})])

async def zdnet_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://www.zdnet.com/meet-the-team/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | ZDNet", " - ZDNet")
    if not og: return ModuleResult()
    url = f"https://www.zdnet.com/meet-the-team/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="zdnet_intel", title=f"ZDNet: {og}", url=url, snippet=f"ZDNet: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "zdnet", "value": h, "url": url, "display_name": og})])

async def computerworld_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://www.computerworld.com/author/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Computerworld", " - Computerworld")
    if not og: return ModuleResult()
    url = f"https://www.computerworld.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="computerworld_intel", title=f"Computerworld: {og}", url=url, snippet=f"Computerworld: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "computerworld", "value": h, "url": url, "display_name": og})])

async def infoworld_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://www.infoworld.com/author/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | InfoWorld", " - InfoWorld")
    if not og: return ModuleResult()
    url = f"https://www.infoworld.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="infoworld_intel", title=f"InfoWorld: {og}", url=url, snippet=f"InfoWorld: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "infoworld", "value": h, "url": url, "display_name": og})])

async def ieee_spectrum_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://spectrum.ieee.org/author/{h}", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | IEEE Spectrum", " - IEEE Spectrum")
    if not og: return ModuleResult()
    url = f"https://spectrum.ieee.org/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="ieee_spectrum_intel", title=f"IEEE Spectrum: {og}", url=url, snippet=f"IEEE Spectrum: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "ieee_spectrum", "value": h, "url": url, "display_name": og})])

async def science_daily_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://www.sciencedaily.com/contributors/{h}.htm", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " -- ScienceDaily", " | ScienceDaily")
    if not og: return ModuleResult()
    url = f"https://www.sciencedaily.com/contributors/{h}.htm"
    return ModuleResult(findings=[Finding(kind="account", source="science_daily_intel", title=f"ScienceDaily: {og}", url=url, snippet=f"ScienceDaily: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "science_daily", "value": h, "url": url, "display_name": og})])

async def new_scientist_intel(client, seed):
    h = _h(seed)
    r = await client.get(f"https://www.newscientist.com/author/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | New Scientist", " - New Scientist")
    if not og: return ModuleResult()
    url = f"https://www.newscientist.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="new_scientist_intel", title=f"New Scientist: {og}", url=url, snippet=f"New Scientist: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "new_scientist", "value": h, "url": url, "display_name": og})])
