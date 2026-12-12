"""European and Eastern social platform arms."""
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

async def xing_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.xing.com/profile/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | XING", " - XING", " – XING")
    if not og: return ModuleResult()
    url = f"https://www.xing.com/profile/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="xing_intel", title=f"XING: {og}", url=url, snippet=f"XING: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"xing_intel","value":h,"url":url,"display_name":og})])

async def viadeo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.viadeo.com/p/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Viadeo", " - Viadeo", " – Viadeo")
    if not og: return ModuleResult()
    url = f"https://www.viadeo.com/p/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="viadeo_intel", title=f"Viadeo: {og}", url=url, snippet=f"Viadeo: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"viadeo_intel","value":h,"url":url,"display_name":og})])

async def skyrock_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.skyrock.com/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Skyrock", " - Skyrock", " – Skyrock")
    if not og: return ModuleResult()
    url = f"https://www.skyrock.com/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="skyrock_intel", title=f"Skyrock: {og}", url=url, snippet=f"Skyrock: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"skyrock_intel","value":h,"url":url,"display_name":og})])

async def copains_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.copainsdavant.linternaute.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Copains d'Avant", " - Copains d'Avant", " – Copains d'Avant")
    if not og: return ModuleResult()
    url = f"https://www.copainsdavant.linternaute.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="copains_intel", title=f"Copains d'Avant: {og}", url=url, snippet=f"Copains d'Avant: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"copains_intel","value":h,"url":url,"display_name":og})])

async def goldenline_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.goldenline.pl/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | GoldenLine", " - GoldenLine", " – GoldenLine")
    if not og: return ModuleResult()
    url = f"https://www.goldenline.pl/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="goldenline_intel", title=f"GoldenLine: {og}", url=url, snippet=f"GoldenLine: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"goldenline_intel","value":h,"url":url,"display_name":og})])

async def nasza_klasa_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://nk.pl/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Nasza Klasa", " - Nasza Klasa", " – Nasza Klasa")
    if not og: return ModuleResult()
    url = f"https://nk.pl/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="nasza_klasa_intel", title=f"Nasza Klasa: {og}", url=url, snippet=f"Nasza Klasa: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"nasza_klasa_intel","value":h,"url":url,"display_name":og})])

async def vk_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://vk.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | VKontakte", " - VKontakte", " – VKontakte")
    if not og: return ModuleResult()
    url = f"https://vk.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="vk_deep_intel", title=f"VKontakte: {og}", url=url, snippet=f"VKontakte: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"vk_deep_intel","value":h,"url":url,"display_name":og})])

async def odnoklassniki_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://ok.ru/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Odnoklassniki", " - Odnoklassniki", " – Odnoklassniki")
    if not og: return ModuleResult()
    url = f"https://ok.ru/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="odnoklassniki_intel", title=f"Odnoklassniki: {og}", url=url, snippet=f"Odnoklassniki: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"odnoklassniki_intel","value":h,"url":url,"display_name":og})])

async def habr_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://habr.com/en/users/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Habr", " - Habr", " – Habr")
    if not og: return ModuleResult()
    url = f"https://habr.com/en/users/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="habr_intel", title=f"Habr: {og}", url=url, snippet=f"Habr: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"habr_intel","value":h,"url":url,"display_name":og})])

async def pikabu_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://pikabu.ru/@{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Pikabu", " - Pikabu", " – Pikabu")
    if not og: return ModuleResult()
    url = f"https://pikabu.ru/@{h}"
    return ModuleResult(findings=[Finding(kind="account", source="pikabu_intel", title=f"Pikabu: {og}", url=url, snippet=f"Pikabu: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"pikabu_intel","value":h,"url":url,"display_name":og})])

async def dtf_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://dtf.ru/u/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | DTF", " - DTF", " – DTF")
    if not og: return ModuleResult()
    url = f"https://dtf.ru/u/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="dtf_intel", title=f"DTF: {og}", url=url, snippet=f"DTF: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"dtf_intel","value":h,"url":url,"display_name":og})])

async def tjournal_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://tjournal.ru/u/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | TJournal", " - TJournal", " – TJournal")
    if not og: return ModuleResult()
    url = f"https://tjournal.ru/u/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="tjournal_intel", title=f"TJournal: {og}", url=url, snippet=f"TJournal: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"tjournal_intel","value":h,"url":url,"display_name":og})])

async def kakao_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://story.kakao.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | KakaoStory", " - KakaoStory", " – KakaoStory")
    if not og: return ModuleResult()
    url = f"https://story.kakao.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="kakao_intel", title=f"KakaoStory: {og}", url=url, snippet=f"KakaoStory: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"kakao_intel","value":h,"url":url,"display_name":og})])

async def band_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://band.us/@{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | BAND", " - BAND", " – BAND")
    if not og: return ModuleResult()
    url = f"https://band.us/@{h}"
    return ModuleResult(findings=[Finding(kind="account", source="band_intel", title=f"BAND: {og}", url=url, snippet=f"BAND: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"band_intel","value":h,"url":url,"display_name":og})])

async def cyworld_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.cyworld.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Cyworld", " - Cyworld", " – Cyworld")
    if not og: return ModuleResult()
    url = f"https://www.cyworld.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="cyworld_intel", title=f"Cyworld: {og}", url=url, snippet=f"Cyworld: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"cyworld_intel","value":h,"url":url,"display_name":og})])
