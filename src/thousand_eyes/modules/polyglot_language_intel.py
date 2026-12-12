"""Language learning, translation, and polyglot community platform arms."""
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

async def italki_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.italki.com/en/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.italki.com/en/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="italki_intel", title=f"italki: {og}", url=url, snippet=f"italki: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"italki_intel","value":h,"url":url,"display_name":og})])

async def tandem_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.tandem.net/de/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.tandem.net/de/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="tandem_intel", title=f"Tandem: {og}", url=url, snippet=f"Tandem: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"tandem_intel","value":h,"url":url,"display_name":og})])

async def hellotalk_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://bbs.hellotalk.com/u/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://bbs.hellotalk.com/u/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="hellotalk_intel", title=f"HelloTalk: {og}", url=url, snippet=f"HelloTalk: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"hellotalk_intel","value":h,"url":url,"display_name":og})])

async def speaky_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.speaky.com/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.speaky.com/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="speaky_intel", title=f"Speaky: {og}", url=url, snippet=f"Speaky: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"speaky_intel","value":h,"url":url,"display_name":og})])

async def lang8_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://lang-8.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://lang-8.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="lang8_intel", title=f"Lang-8: {og}", url=url, snippet=f"Lang-8: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"lang8_intel","value":h,"url":url,"display_name":og})])

async def lernu_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://lernu.net/en/profilo/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://lernu.net/en/profilo/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="lernu_intel", title=f"lernu.net: {og}", url=url, snippet=f"lernu.net: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"lernu_intel","value":h,"url":url,"display_name":og})])

async def esperanto_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.esperanto-usa.org/member/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.esperanto-usa.org/member/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="esperanto_intel", title=f"Esperanto USA: {og}", url=url, snippet=f"Esperanto USA: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"esperanto_intel","value":h,"url":url,"display_name":og})])

async def clozemaster_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.clozemaster.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.clozemaster.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="clozemaster_intel", title=f"Clozemaster: {og}", url=url, snippet=f"Clozemaster: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"clozemaster_intel","value":h,"url":url,"display_name":og})])

async def anki_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://ankiweb.net/shared/decks?author={h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://ankiweb.net/shared/decks?author={h}"
    return ModuleResult(findings=[Finding(kind="account", source="anki_intel", title=f"AnkiWeb: {og}", url=url, snippet=f"AnkiWeb: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"anki_intel","value":h,"url":url,"display_name":og})])

async def memrise_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://app.memrise.com/user/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Memrise")
    if not og: return ModuleResult()
    url = f"https://app.memrise.com/user/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="memrise_intel", title=f"Memrise: {og}", url=url, snippet=f"Memrise: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"memrise_intel","value":h,"url":url,"display_name":og})])

async def rosetta_stone_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://community.rosettastone.com/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://community.rosettastone.com/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="rosetta_stone_intel", title=f"Rosetta Stone: {og}", url=url, snippet=f"Rosetta Stone: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"rosetta_stone_intel","value":h,"url":url,"display_name":og})])

async def babbel_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.babbel.com/en/magazine/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.babbel.com/en/magazine/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="babbel_intel", title=f"Babbel: {og}", url=url, snippet=f"Babbel: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"babbel_intel","value":h,"url":url,"display_name":og})])

async def forvo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://forvo.com/user/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Forvo")
    if not og: return ModuleResult()
    url = f"https://forvo.com/user/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="forvo_intel", title=f"Forvo: {og}", url=url, snippet=f"Forvo: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"forvo_intel","value":h,"url":url,"display_name":og})])

async def omniglot_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.omniglot.com/author/{h}.htm", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.omniglot.com/author/{h}.htm"
    return ModuleResult(findings=[Finding(kind="account", source="omniglot_intel", title=f"Omniglot: {og}", url=url, snippet=f"Omniglot: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"omniglot_intel","value":h,"url":url,"display_name":og})])

async def fluentin3months_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.fluentin3months.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _og(r.text)
    if not og: return ModuleResult()
    url = f"https://www.fluentin3months.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="fluentin3months_intel", title=f"Fluent in 3 Months: {og}", url=url, snippet=f"Fluent in 3 Months: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"fluentin3months_intel","value":h,"url":url,"display_name":og})])
