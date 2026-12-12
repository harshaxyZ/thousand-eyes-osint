"""Video content creator, YouTube community, and streaming platform arms."""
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

async def youtube_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.youtube.com/@{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - YouTube")
    if not og: return ModuleResult()
    url = f"https://www.youtube.com/@{h}"
    return ModuleResult(findings=[Finding(kind="account", source="youtube_deep_intel", title=f"YouTube: {og}", url=url, snippet=f"YouTube: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"youtube_deep_intel","value":h,"url":url,"display_name":og})])

async def vimeo_creator_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://vimeo.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " on Vimeo")
    if not og: return ModuleResult()
    url = f"https://vimeo.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="vimeo_creator_intel", title=f"Vimeo: {og}", url=url, snippet=f"Vimeo: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"vimeo_creator_intel","value":h,"url":url,"display_name":og})])

async def dailymotion_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.dailymotion.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Dailymotion")
    if not og: return ModuleResult()
    url = f"https://www.dailymotion.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="dailymotion_deep_intel", title=f"Dailymotion: {og}", url=url, snippet=f"Dailymotion: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"dailymotion_deep_intel","value":h,"url":url,"display_name":og})])

async def streamlabs_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://streamlabs.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://streamlabs.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="streamlabs_intel", title=f"Streamlabs: {og}", url=url, snippet=f"Streamlabs: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"streamlabs_intel","value":h,"url":url,"display_name":og})])

async def streamelements_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://streamelements.com/{h}/activity", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://streamelements.com/{h}/activity"
    return ModuleResult(findings=[Finding(kind="account", source="streamelements_intel", title=f"StreamElements: {og}", url=url, snippet=f"StreamElements: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"streamelements_intel","value":h,"url":url,"display_name":og})])

async def clips_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.twitch.tv/{h}/clips", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " - Twitch")
    if not og: return ModuleResult()
    url = f"https://www.twitch.tv/{h}/clips"
    return ModuleResult(findings=[Finding(kind="account", source="clips_intel", title=f"Twitch Clips: {og}", url=url, snippet=f"Twitch Clips: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"clips_intel","value":h,"url":url,"display_name":og})])

async def medal_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://medal.tv/u/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Medal.tv")
    if not og: return ModuleResult()
    url = f"https://medal.tv/u/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="medal_intel", title=f"Medal.tv: {og}", url=url, snippet=f"Medal.tv: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"medal_intel","value":h,"url":url,"display_name":og})])

async def outplayed_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://outplayed.tv/u/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://outplayed.tv/u/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="outplayed_intel", title=f"Outplayed.tv: {og}", url=url, snippet=f"Outplayed.tv: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"outplayed_intel","value":h,"url":url,"display_name":og})])

async def nimo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.nimo.tv/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.nimo.tv/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="nimo_intel", title=f"Nimo TV: {og}", url=url, snippet=f"Nimo TV: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"nimo_intel","value":h,"url":url,"display_name":og})])

async def bigo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.bigo.tv/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.bigo.tv/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="bigo_intel", title=f"BIGO LIVE: {og}", url=url, snippet=f"BIGO LIVE: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"bigo_intel","value":h,"url":url,"display_name":og})])

async def trovo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://trovo.live/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://trovo.live/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="trovo_intel", title=f"Trovo: {og}", url=url, snippet=f"Trovo: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"trovo_intel","value":h,"url":url,"display_name":og})])

async def caffeine_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.caffeine.tv/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.caffeine.tv/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="caffeine_intel", title=f"Caffeine.tv: {og}", url=url, snippet=f"Caffeine.tv: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"caffeine_intel","value":h,"url":url,"display_name":og})])

async def theta_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.theta.tv/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.theta.tv/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="theta_intel", title=f"Theta.tv: {og}", url=url, snippet=f"Theta.tv: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"theta_intel","value":h,"url":url,"display_name":og})])

async def coil_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://coil.com/u/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://coil.com/u/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="coil_intel", title=f"Coil: {og}", url=url, snippet=f"Coil: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"coil_intel","value":h,"url":url,"display_name":og})])

async def radiopublic_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://radiopublic.com/episodes/series/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://radiopublic.com/episodes/series/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="radiopublic_intel", title=f"RadioPublic: {og}", url=url, snippet=f"RadioPublic: {og}", evidence="profile_page", tier=1, data={"class":"account","platform":"radiopublic_intel","value":h,"url":url,"display_name":og})])
