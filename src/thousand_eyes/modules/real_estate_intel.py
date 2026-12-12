"""Real estate, property, and housing platform arms."""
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

async def zillow_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.zillow.com/profile/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Zillow", " - Zillow")
    if not og: return ModuleResult()
    url = f"https://www.zillow.com/profile/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="zillow_intel", title=f"Zillow: {og}", url=url, snippet=f"Zillow: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "zillow", "value": h, "url": url, "display_name": og})])

async def trulia_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.trulia.com/real_estate_agents/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Trulia", " - Trulia")
    if not og: return ModuleResult()
    url = f"https://www.trulia.com/real_estate_agents/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="trulia_intel", title=f"Trulia: {og}", url=url, snippet=f"Trulia: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "trulia", "value": h, "url": url, "display_name": og})])

async def realtor_com_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.realtor.com/realestateagents/{h}", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | realtor.com", " - realtor.com")
    if not og: return ModuleResult()
    url = f"https://www.realtor.com/realestateagents/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="realtor_com_intel", title=f"Realtor.com: {og}", url=url, snippet=f"Realtor.com: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "realtor_com", "value": h, "url": url, "display_name": og})])

async def redfin_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.redfin.com/real-estate-agents/{h}", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Redfin", " - Redfin")
    if not og: return ModuleResult()
    url = f"https://www.redfin.com/real-estate-agents/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="redfin_intel", title=f"Redfin: {og}", url=url, snippet=f"Redfin: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "redfin", "value": h, "url": url, "display_name": og})])

async def apartments_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.apartments.com/renter/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Apartments.com", " - Apartments.com")
    if not og: return ModuleResult()
    url = f"https://www.apartments.com/renter/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="apartments_intel", title=f"Apartments.com: {og}", url=url, snippet=f"Apartments.com: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "apartments", "value": h, "url": url, "display_name": og})])

async def loopnet_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.loopnet.com/profile/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | LoopNet", " - LoopNet")
    if not og: return ModuleResult()
    url = f"https://www.loopnet.com/profile/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="loopnet_intel", title=f"LoopNet: {og}", url=url, snippet=f"LoopNet: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "loopnet", "value": h, "url": url, "display_name": og})])

async def costar_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.costar.com/member/{h}", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | CoStar", " - CoStar")
    if not og: return ModuleResult()
    url = f"https://www.costar.com/member/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="costar_intel", title=f"CoStar: {og}", url=url, snippet=f"CoStar: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "costar", "value": h, "url": url, "display_name": og})])

async def biggerpockets_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.biggerpockets.com/users/{h}", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | BiggerPockets", " - BiggerPockets")
    if not og: return ModuleResult()
    url = f"https://www.biggerpockets.com/users/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="biggerpockets_intel", title=f"BiggerPockets: {og}", url=url, snippet=f"BiggerPockets: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "biggerpockets", "value": h, "url": url, "display_name": og})])

async def curbed_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.curbed.com/author/{h}", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Curbed", " - Curbed")
    if not og: return ModuleResult()
    url = f"https://www.curbed.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="curbed_intel", title=f"Curbed: {og}", url=url, snippet=f"Curbed: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "curbed", "value": h, "url": url, "display_name": og})])

async def point2homes_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.point2homes.com/real-estate-agents/{h}.html", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Point2", " - Point2")
    if not og: return ModuleResult()
    url = f"https://www.point2homes.com/real-estate-agents/{h}.html"
    return ModuleResult(findings=[Finding(kind="account", source="point2homes_intel", title=f"Point2: {og}", url=url, snippet=f"Point2: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "point2homes", "value": h, "url": url, "display_name": og})])

async def rightmove_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.rightmove.co.uk/estate-agents/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Rightmove", " - Rightmove")
    if not og: return ModuleResult()
    url = f"https://www.rightmove.co.uk/estate-agents/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="rightmove_intel", title=f"Rightmove: {og}", url=url, snippet=f"Rightmove: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "rightmove", "value": h, "url": url, "display_name": og})])

async def zoopla_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.zoopla.co.uk/find-agents/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Zoopla", " - Zoopla")
    if not og: return ModuleResult()
    url = f"https://www.zoopla.co.uk/find-agents/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="zoopla_intel", title=f"Zoopla: {og}", url=url, snippet=f"Zoopla: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "zoopla", "value": h, "url": url, "display_name": og})])

async def domain_com_au_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    r = await client.get(f"https://www.domain.com.au/real-estate-agencies/{h}/", headers=_UA)
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Domain", " - Domain")
    if not og: return ModuleResult()
    url = f"https://www.domain.com.au/real-estate-agencies/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="domain_com_au_intel", title=f"Domain AU: {og}", url=url, snippet=f"Domain AU: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "domain_com_au", "value": h, "url": url, "display_name": og})])
