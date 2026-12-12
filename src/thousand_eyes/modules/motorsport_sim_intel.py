"""Motorsport, racing games, and driving simulator platform intelligence."""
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


async def iracingsim_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://members.iracing.com/membersite/member/CareerStats.do?custid={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | iRacing", " - iRacing")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="iracingsim_intel",
        title=f"iRacing: {og}", url=url,
        snippet=f"iRacing member: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "iracingsim_intel", "value": h, "url": url, "display_name": og}
    )])


async def rf2_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://rf2statusmonitor.appspot.com/api/driver/{h}"
    try:
        r = await client.get(url, headers={"Accept": "application/json", **_UA})
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json()
    except Exception:
        return ModuleResult()
    name = d.get("name") if isinstance(d, dict) else None
    if not name:
        return ModuleResult()
    profile_url = f"https://rf2statusmonitor.appspot.com/driver/{h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="rf2_intel",
        title=f"rFactor2: {name}", url=profile_url,
        snippet=f"rFactor2 driver: {name}", evidence="api_response", tier=2,
        data={"class": "account", "platform": "rf2_intel", "value": h, "url": profile_url, "display_name": name}
    )])


async def assetto_corsa_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.assettocorsacompetizione.it/en/driver/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Assetto Corsa Competizione", " - Assetto Corsa Competizione", " | ACC", " - ACC")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="assetto_corsa_intel",
        title=f"Assetto Corsa: {og}", url=url,
        snippet=f"Assetto Corsa Competizione driver: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "assetto_corsa_intel", "value": h, "url": url, "display_name": og}
    )])


async def motorsport_games_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.motorsportgames.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Motorsport Games", " - Motorsport Games")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="motorsport_games_intel",
        title=f"Motorsport Games: {og}", url=url,
        snippet=f"Motorsport Games profile: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "motorsport_games_intel", "value": h, "url": url, "display_name": og}
    )])


async def dirt_rally_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = "https://www.codemasters.com/game/dirt-rally-2-0/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Codemasters", " - Codemasters")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="dirt_rally_intel",
        title=f"DiRT Rally: {og}", url=url,
        snippet=f"DiRT/WRC community: {og}", evidence="profile_page", tier=3,
        data={"class": "account", "platform": "dirt_rally_intel", "value": h, "url": url, "display_name": og}
    )])


async def gran_turismo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.gran-turismo.com/us/gts/user/profile/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Gran Turismo", " - Gran Turismo", " | GT Sport", " - GT Sport")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="gran_turismo_intel",
        title=f"Gran Turismo: {og}", url=url,
        snippet=f"Gran Turismo Sport profile: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "gran_turismo_intel", "value": h, "url": url, "display_name": og}
    )])


async def forza_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.forzamotorsport.net/en-US/leaderboard?handle={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Forza Motorsport", " - Forza Motorsport", " | Forza", " - Forza")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="forza_intel",
        title=f"Forza Motorsport: {og}", url=url,
        snippet=f"Forza Motorsport leaderboard: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "forza_intel", "value": h, "url": url, "display_name": og}
    )])


async def nascar_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.nascar.com/driver/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | NASCAR", " - NASCAR")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="nascar_intel",
        title=f"NASCAR: {og}", url=url,
        snippet=f"NASCAR driver/fan: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "nascar_intel", "value": h, "url": url, "display_name": og}
    )])


async def indycar_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.indycar.com/drivers/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | IndyCar", " - IndyCar", " | INDYCAR", " - INDYCAR")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="indycar_intel",
        title=f"IndyCar: {og}", url=url,
        snippet=f"IndyCar driver/fan: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "indycar_intel", "value": h, "url": url, "display_name": og}
    )])


async def f1_forum_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://community.f1.com/u/{h}.json"
    try:
        r = await client.get(url, headers={"Accept": "application/json", **_UA})
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json()
    except Exception:
        return ModuleResult()
    name = d.get("user", {}).get("name") if isinstance(d, dict) else None
    if not name:
        return ModuleResult()
    profile_url = f"https://community.f1.com/u/{h}"
    return ModuleResult(findings=[Finding(
        kind="account", source="f1_forum_intel",
        title=f"F1 Community: {name}", url=profile_url,
        snippet=f"F1 official forum member: {name}", evidence="api_response", tier=2,
        data={"class": "account", "platform": "f1_forum_intel", "value": h, "url": profile_url, "display_name": name}
    )])


async def autosport_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://www.autosport.com/member/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Autosport", " - Autosport")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="autosport_intel",
        title=f"Autosport: {og}", url=url,
        snippet=f"Autosport community member: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "autosport_intel", "value": h, "url": url, "display_name": og}
    )])


async def speedhive_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://speedhive.mylaps.com/Sessions?timingId={h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | SpeedHive", " - SpeedHive", " | MYLAPS", " - MYLAPS")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="speedhive_intel",
        title=f"SpeedHive: {og}", url=url,
        snippet=f"SpeedHive timing profile: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "speedhive_intel", "value": h, "url": url, "display_name": og}
    )])


async def pitskill_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://pitskill.io/drivers/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | PitSkill", " - PitSkill")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="pitskill_intel",
        title=f"PitSkill: {og}", url=url,
        snippet=f"PitSkill sim racing driver: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "pitskill_intel", "value": h, "url": url, "display_name": og}
    )])


async def simresults_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://simresults.net/racing/driver/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | SimResults", " - SimResults")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="simresults_intel",
        title=f"SimResults: {og}", url=url,
        snippet=f"SimResults racing driver: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "simresults_intel", "value": h, "url": url, "display_name": og}
    )])


async def traxion_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    url = f"https://traxion.gg/author/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Traxion.GG", " - Traxion.GG", " | Traxion", " - Traxion")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(
        kind="account", source="traxion_intel",
        title=f"Traxion.GG: {og}", url=url,
        snippet=f"Traxion.gg sim racing author: {og}", evidence="profile_page", tier=2,
        data={"class": "account", "platform": "traxion_intel", "value": h, "url": url, "display_name": og}
    )])
