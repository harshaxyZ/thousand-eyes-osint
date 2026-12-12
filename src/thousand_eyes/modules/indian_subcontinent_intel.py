"""Indian subcontinent and South Asian digital platform arms."""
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


async def sharechat_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://sharechat.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | ShareChat", " - ShareChat")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="sharechat_intel", title=f"ShareChat: {og}", url=url, snippet=f"ShareChat: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "sharechat", "value": h, "url": url, "display_name": og})])


async def moj_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://mojapp.in/@{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Moj", " - Moj")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="moj_intel", title=f"Moj: {og}", url=url, snippet=f"Moj: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "moj", "value": h, "url": url, "display_name": og})])


async def chingari_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://chingari.io/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Chingari", " - Chingari")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="chingari_intel", title=f"Chingari: {og}", url=url, snippet=f"Chingari: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "chingari", "value": h, "url": url, "display_name": og})])


async def roposo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.roposo.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Roposo", " - Roposo")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="roposo_intel", title=f"Roposo: {og}", url=url, snippet=f"Roposo: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "roposo", "value": h, "url": url, "display_name": og})])


async def koo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.kooapp.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Koo", " - Koo")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="koo_intel", title=f"Koo: {og}", url=url, snippet=f"Koo: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "koo", "value": h, "url": url, "display_name": og})])


async def naukri_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.naukri.com/mnjuser/profile?id={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Naukri.com", " - Naukri.com", " | Naukri", " - Naukri")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="naukri_intel", title=f"Naukri: {og}", url=url, snippet=f"Naukri: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "naukri", "value": h, "url": url, "display_name": og})])


async def shine_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.shine.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Shine.com", " - Shine.com", " | Shine", " - Shine")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="shine_intel", title=f"Shine: {og}", url=url, snippet=f"Shine: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "shine", "value": h, "url": url, "display_name": og})])


async def internshala_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://internshala.com/student/detail/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Internshala", " - Internshala")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="internshala_intel", title=f"Internshala: {og}", url=url, snippet=f"Internshala: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "internshala", "value": h, "url": url, "display_name": og})])


async def iimjobs_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.iimjobs.com/candidate-profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | IIMJobs", " - IIMJobs")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="iimjobs_intel", title=f"IIMJobs: {og}", url=url, snippet=f"IIMJobs: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "iimjobs", "value": h, "url": url, "display_name": og})])


async def glassdoor_india_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.glassdoor.co.in/profile/overview.htm?userId={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Glassdoor", " - Glassdoor")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="glassdoor_india_intel", title=f"Glassdoor India: {og}", url=url, snippet=f"Glassdoor India: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "glassdoor_india", "value": h, "url": url, "display_name": og})])


async def indiamart_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.indiamart.com/company/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | IndiaMART", " - IndiaMART", " | IndiaMart", " - IndiaMart")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="indiamart_intel", title=f"IndiaMart: {og}", url=url, snippet=f"IndiaMart: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "indiamart", "value": h, "url": url, "display_name": og})])


async def quora_india_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.quora.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Quora")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="quora_india_intel", title=f"Quora: {og}", url=url, snippet=f"Quora: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "quora", "value": h, "url": url, "display_name": og})])


async def scroll_in_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://scroll.in/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Scroll.in", " - Scroll.in")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="scroll_in_intel", title=f"Scroll.in: {og}", url=url, snippet=f"Scroll.in: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "scroll_in", "value": h, "url": url, "display_name": og})])


async def the_wire_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://thewire.in/author/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | The Wire", " - The Wire")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="the_wire_intel", title=f"The Wire: {og}", url=url, snippet=f"The Wire: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "the_wire", "value": h, "url": url, "display_name": og})])


async def ndtv_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.ndtv.com/reporters/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | NDTV.com", " - NDTV.com", " | NDTV", " - NDTV")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="ndtv_intel", title=f"NDTV: {og}", url=url, snippet=f"NDTV: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "ndtv", "value": h, "url": url, "display_name": og})])
