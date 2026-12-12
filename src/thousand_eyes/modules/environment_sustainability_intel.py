"""Environmental, sustainability, and climate/nature platform intelligence.

Covers platforms where naturalists, hikers, climbers, conservationists, and
climate activists share observations, trip logs, ascents, and sustainability
commitments:
  iNaturalist, eBird, AllTrails, Strava (deep), Peakbagger, SummitPost,
  Mountain Project, 8a.nu, Wilderness Connect, Global Forest Watch,
  Carbon Independent, Re:wild, MIT Climate CoLab, Greenpeace Community,
  Trees for All.
"""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()


def _og(html: str) -> str:
    m = re.search(
        r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
        r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def inat_intel(client: Client, seed: str) -> ModuleResult:
    """iNaturalist — nature observation social network (JSON API)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="inat_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://api.inaturalist.org/v1/users/{h}?per_page=1"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            data = r.json()
            results = data.get("results", [])
            if results:
                u = results[0]
                username = u.get("login", h)
                obs = u.get("observations_count", 0)
                species = u.get("species_counts_count") or u.get("species_count", 0)
                bio = (u.get("description") or "")[:120]
                profile_url = f"https://www.inaturalist.org/people/{username}"
                snippet = f"iNaturalist: {obs} observations, {species} species"
                if bio:
                    snippet += f" | bio: {bio}"
                findings.append(Finding(
                    kind="account", source="inat_intel",
                    title=f"iNaturalist: {username}",
                    url=profile_url,
                    snippet=snippet,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "inaturalist",
                          "value": username, "url": profile_url,
                          "observations_count": obs,
                          "species_count": species},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def ebirdlist_intel(client: Client, seed: str) -> ModuleResult:
    """eBird — citizen science birding checklists and life lists."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="ebirdlist_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://ebird.org/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | eBird", " | eBird.org")
            if title:
                findings.append(Finding(
                    kind="account", source="ebirdlist_intel",
                    title=f"eBird: {title}",
                    url=url,
                    snippet=f"eBird birding profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "ebird",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def alltrails_deep_intel(client: Client, seed: str) -> ModuleResult:
    """AllTrails — hiking, running, and trail activity profiles."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="alltrails_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://www.alltrails.com/members/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="alltrails_deep_intel",
                    title=f"AllTrails: {title}",
                    url=url,
                    snippet=f"AllTrails member profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "alltrails",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def strava_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Strava — running/cycling athlete profiles (og:title deep check)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="strava_deep_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://www.strava.com/athletes/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Strava", " on Strava")
            if title:
                findings.append(Finding(
                    kind="account", source="strava_deep_intel",
                    title=f"Strava athlete: {title}",
                    url=url,
                    snippet=f"Strava profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "strava",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def peakbagger_intel(client: Client, seed: str) -> ModuleResult:
    """Peakbagger — mountaineering and peak bagging logbook."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="peakbagger_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://www.peakbagger.com/climber/climber.aspx?cid={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="peakbagger_intel",
                    title=f"Peakbagger: {title}",
                    url=url,
                    snippet=f"Peakbagger mountaineering profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "peakbagger",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def summitpost_intel(client: Client, seed: str) -> ModuleResult:
    """SummitPost — climbing and mountaineering community profiles."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="summitpost_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://www.summitpost.org/user_profile.php?user_id={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="summitpost_intel",
                    title=f"SummitPost: {title}",
                    url=url,
                    snippet=f"SummitPost climbing profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "summitpost",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def mountainproject_intel(client: Client, seed: str) -> ModuleResult:
    """Mountain Project — rock climbing route database and community."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="mountainproject_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://www.mountainproject.com/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="mountainproject_intel",
                    title=f"Mountain Project: {title}",
                    url=url,
                    snippet=f"Mountain Project climber profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "mountainproject",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def cragconnect_intel(client: Client, seed: str) -> ModuleResult:
    """8a.nu — climbing logbook and ascent tracker."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="cragconnect_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://www.8a.nu/user/{h}/sportclimbing"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="cragconnect_intel",
                    title=f"8a.nu: {title}",
                    url=url,
                    snippet=f"8a.nu climbing logbook: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "8a_nu",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def wildernessconnect_intel(client: Client, seed: str) -> ModuleResult:
    """Wilderness Connect — National Wilderness Preservation System user search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="wildernessconnect_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://wilderness.net/NWPS/searchWild?searchType=user&searchStr={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="wildernessconnect_intel",
                    title=f"Wilderness Connect: {title}",
                    url=url,
                    snippet=f"Wilderness Connect user: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "wilderness_connect",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def globalforestwatch_intel(client: Client, seed: str) -> ModuleResult:
    """Global Forest Watch — deforestation monitoring and conservation profiles."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="globalforestwatch_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://www.globalforestwatch.org/my-gfw/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="globalforestwatch_intel",
                    title=f"Global Forest Watch: {title}",
                    url=url,
                    snippet=f"Global Forest Watch profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "globalforestwatch",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def carbonfootprint_intel(client: Client, seed: str) -> ModuleResult:
    """Carbon Independent — personal carbon footprint tracker profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="carbonfootprint_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://www.carbonindependent.org/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="carbonfootprint_intel",
                    title=f"Carbon Independent: {title}",
                    url=url,
                    snippet=f"Carbon Independent climate profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "carbonindependent",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def replanet_intel(client: Client, seed: str) -> ModuleResult:
    """Re:wild (rewild.org) — wildlife conservation story search."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="replanet_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://rewild.org/stories/?q={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="replanet_intel",
                    title=f"Re:wild: {title}",
                    url=url,
                    snippet=f"Re:wild conservation stories: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "rewild",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def climatecolab_intel(client: Client, seed: str) -> ModuleResult:
    """MIT Climate CoLab — climate solutions crowdsourcing platform."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="climatecolab_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://www.climatecolab.org/members/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="climatecolab_intel",
                    title=f"MIT Climate CoLab: {title}",
                    url=url,
                    snippet=f"MIT Climate CoLab member: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "climatecolab",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def greenpeace_intel(client: Client, seed: str) -> ModuleResult:
    """Greenpeace Community — environmental activist community profiles."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="greenpeace_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://community.greenpeace.org/members/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="greenpeace_intel",
                    title=f"Greenpeace Community: {title}",
                    url=url,
                    snippet=f"Greenpeace activist community member: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "greenpeace_community",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)


async def treesforall_intel(client: Client, seed: str) -> ModuleResult:
    """Trees for All — reforestation donation and participant profiles."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="treesforall_intel: no handle")
    findings: list[Finding] = []
    try:
        url = f"https://treesforall.nl/en/participants/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="treesforall_intel",
                    title=f"Trees for All: {title}",
                    url=url,
                    snippet=f"Trees for All reforestation participant: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "treesforall",
                          "value": h, "url": url},
                ))
    except Exception:
        pass
    return ModuleResult(findings=findings)
