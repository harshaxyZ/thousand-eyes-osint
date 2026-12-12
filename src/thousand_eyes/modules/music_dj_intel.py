"""Music production, DJ, and audio platform arms."""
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

async def discogs_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.discogs.com/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Discogs", " - Discogs", " — Discogs")
    if not og: return ModuleResult()
    url = f"https://www.discogs.com/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="discogs_deep_intel", title=f"Discogs: {og}", url=url, snippet=f"Discogs: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"discogs_deep_intel","value":h,"url":url,"display_name":og})])

async def rateyourmusic_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://rateyourmusic.com/~{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Rate Your Music", " - Rate Your Music", " — Rate Your Music")
    if not og: return ModuleResult()
    url = f"https://rateyourmusic.com/~{h}"
    return ModuleResult(findings=[Finding(kind="account", source="rateyourmusic_intel", title=f"Rate Your Music: {og}", url=url, snippet=f"Rate Your Music: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"rateyourmusic_intel","value":h,"url":url,"display_name":og})])

async def soundcloud_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://soundcloud.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | SoundCloud", " - SoundCloud", " — SoundCloud")
    if not og: return ModuleResult()
    url = f"https://soundcloud.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="soundcloud_deep_intel", title=f"SoundCloud: {og}", url=url, snippet=f"SoundCloud: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"soundcloud_deep_intel","value":h,"url":url,"display_name":og})])

async def bandcamp_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://{h}.bandcamp.com/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Bandcamp", " - Bandcamp", " — Bandcamp")
    if not og: return ModuleResult()
    url = f"https://{h}.bandcamp.com/"
    return ModuleResult(findings=[Finding(kind="account", source="bandcamp_deep_intel", title=f"Bandcamp: {og}", url=url, snippet=f"Bandcamp: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"bandcamp_deep_intel","value":h,"url":url,"display_name":og})])

async def last_fm_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.last.fm/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Last.fm", " - Last.fm", " — Last.fm")
    if not og: return ModuleResult()
    url = f"https://www.last.fm/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="last_fm_deep_intel", title=f"Last.fm: {og}", url=url, snippet=f"Last.fm: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"last_fm_deep_intel","value":h,"url":url,"display_name":og})])

async def mixcloud_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.mixcloud.com/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Mixcloud", " - Mixcloud", " — Mixcloud")
    if not og: return ModuleResult()
    url = f"https://www.mixcloud.com/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="mixcloud_intel", title=f"Mixcloud: {og}", url=url, snippet=f"Mixcloud: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"mixcloud_intel","value":h,"url":url,"display_name":og})])

async def audiomack_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://audiomack.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Audiomack", " - Audiomack", " — Audiomack")
    if not og: return ModuleResult()
    url = f"https://audiomack.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="audiomack_intel", title=f"Audiomack: {og}", url=url, snippet=f"Audiomack: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"audiomack_intel","value":h,"url":url,"display_name":og})])

async def reverbnation_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.reverbnation.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | ReverbNation", " - ReverbNation", " — ReverbNation")
    if not og: return ModuleResult()
    url = f"https://www.reverbnation.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="reverbnation_intel", title=f"ReverbNation: {og}", url=url, snippet=f"ReverbNation: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"reverbnation_intel","value":h,"url":url,"display_name":og})])

async def djtechtools_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.djtechtools.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | DJ Techtools", " - DJ Techtools", " — DJ Techtools")
    if not og: return ModuleResult()
    url = f"https://www.djtechtools.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="djtechtools_intel", title=f"DJ Techtools: {og}", url=url, snippet=f"DJ Techtools: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"djtechtools_intel","value":h,"url":url,"display_name":og})])

async def resident_advisor_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://ra.co/dj/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Resident Advisor", " - Resident Advisor", " — Resident Advisor")
    if not og: return ModuleResult()
    url = f"https://ra.co/dj/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="resident_advisor_intel", title=f"Resident Advisor: {og}", url=url, snippet=f"Resident Advisor: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"resident_advisor_intel","value":h,"url":url,"display_name":og})])

async def traxsource_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.traxsource.com/artist/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Traxsource", " - Traxsource", " — Traxsource")
    if not og: return ModuleResult()
    url = f"https://www.traxsource.com/artist/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="traxsource_intel", title=f"Traxsource: {og}", url=url, snippet=f"Traxsource: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"traxsource_intel","value":h,"url":url,"display_name":og})])

async def beatport_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.beatport.com/artist/{h}/1", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Beatport", " - Beatport", " — Beatport")
    if not og: return ModuleResult()
    url = f"https://www.beatport.com/artist/{h}/1"
    return ModuleResult(findings=[Finding(kind="account", source="beatport_intel", title=f"Beatport: {og}", url=url, snippet=f"Beatport: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"beatport_intel","value":h,"url":url,"display_name":og})])

async def splice_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://splice.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Splice", " - Splice", " — Splice")
    if not og: return ModuleResult()
    url = f"https://splice.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="splice_intel", title=f"Splice: {og}", url=url, snippet=f"Splice: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"splice_intel","value":h,"url":url,"display_name":og})])

async def landr_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.landr.com/en/artist/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | LANDR", " - LANDR", " — LANDR")
    if not og: return ModuleResult()
    url = f"https://www.landr.com/en/artist/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="landr_intel", title=f"LANDR: {og}", url=url, snippet=f"LANDR: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"landr_intel","value":h,"url":url,"display_name":og})])

async def soundbetter_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://soundbetter.com/profiles/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | SoundBetter", " - SoundBetter", " — SoundBetter")
    if not og: return ModuleResult()
    url = f"https://soundbetter.com/profiles/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="soundbetter_intel", title=f"SoundBetter: {og}", url=url, snippet=f"SoundBetter: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"soundbetter_intel","value":h,"url":url,"display_name":og})])
