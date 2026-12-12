"""HR, recruiting, talent acquisition, and job platform community arms."""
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

async def toptal_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.toptal.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Toptal")
    if not og: return ModuleResult()
    url = f"https://www.toptal.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="toptal_intel", title=f"Toptal: {og}", url=url, snippet=f"Toptal: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"toptal_intel","value":h,"url":url,"display_name":og})])

async def indeed_profile_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://my.indeed.com/p/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://my.indeed.com/p/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="indeed_profile_intel", title=f"Indeed: {og}", url=url, snippet=f"Indeed: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"indeed_profile_intel","value":h,"url":url,"display_name":og})])

async def hired_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://hired.com/talent/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://hired.com/talent/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="hired_intel", title=f"Hired: {og}", url=url, snippet=f"Hired: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"hired_intel","value":h,"url":url,"display_name":og})])

async def angel_list_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://wellfound.com/u/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://wellfound.com/u/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="angel_list_intel", title=f"Wellfound: {og}", url=url, snippet=f"Wellfound: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"angel_list_intel","value":h,"url":url,"display_name":og})])

async def dice_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.dice.com/member/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.dice.com/member/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="dice_intel", title=f"Dice: {og}", url=url, snippet=f"Dice: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"dice_intel","value":h,"url":url,"display_name":og})])

async def monster_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.monster.com/profile/detail/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.monster.com/profile/detail/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="monster_intel", title=f"Monster: {og}", url=url, snippet=f"Monster: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"monster_intel","value":h,"url":url,"display_name":og})])

async def ziprecruiter_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.ziprecruiter.com/profile/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.ziprecruiter.com/profile/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="ziprecruiter_intel", title=f"ZipRecruiter: {og}", url=url, snippet=f"ZipRecruiter: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"ziprecruiter_intel","value":h,"url":url,"display_name":og})])

async def glassdoor_profile_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.glassdoor.com/member/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.glassdoor.com/member/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="glassdoor_profile_intel", title=f"Glassdoor: {og}", url=url, snippet=f"Glassdoor: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"glassdoor_profile_intel","value":h,"url":url,"display_name":og})])

async def linkedin_recruiter_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.linkedin.com/in/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | LinkedIn")
    if not og: return ModuleResult()
    url = f"https://www.linkedin.com/in/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="linkedin_recruiter_intel", title=f"LinkedIn: {og}", url=url, snippet=f"LinkedIn: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"linkedin_recruiter_intel","value":h,"url":url,"display_name":og})])

async def behance_work_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.behance.net/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " on Behance")
    if not og: return ModuleResult()
    url = f"https://www.behance.net/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="behance_work_intel", title=f"Behance: {og}", url=url, snippet=f"Behance: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"behance_work_intel","value":h,"url":url,"display_name":og})])

async def portfolio_box_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.portfoliobox.net/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.portfoliobox.net/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="portfolio_box_intel", title=f"PortfolioBox: {og}", url=url, snippet=f"PortfolioBox: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"portfolio_box_intel","value":h,"url":url,"display_name":og})])

async def coroflot_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.coroflot.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.coroflot.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="coroflot_intel", title=f"Coroflot: {og}", url=url, snippet=f"Coroflot: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"coroflot_intel","value":h,"url":url,"display_name":og})])

async def creativepool_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://creativepool.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://creativepool.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="creativepool_intel", title=f"Creative Pool: {og}", url=url, snippet=f"Creative Pool: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"creativepool_intel","value":h,"url":url,"display_name":og})])

async def carbonmade_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://{h}.carbonmade.com/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://{h}.carbonmade.com/"
    return ModuleResult(findings=[Finding(kind="account", source="carbonmade_intel", title=f"Carbonmade: {og}", url=url, snippet=f"Carbonmade: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"carbonmade_intel","value":h,"url":url,"display_name":og})])

async def about_me_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://about.me/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | about.me")
    if not og: return ModuleResult()
    url = f"https://about.me/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="about_me_intel", title=f"About.me: {og}", url=url, snippet=f"About.me: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"about_me_intel","value":h,"url":url,"display_name":og})])
