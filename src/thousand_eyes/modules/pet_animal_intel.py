"""Pet, animal, and veterinary community platform arms."""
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


async def petfinder_intel(client: Client, seed: str) -> ModuleResult:
    """Petfinder.com shelter/rescue user profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://www.petfinder.com/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Petfinder", " - Petfinder")
    if not og:
        return ModuleResult()
    url = f"https://www.petfinder.com/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="petfinder_intel", title=f"Petfinder: {og}", url=url, snippet=f"Petfinder: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "petfinder_intel", "value": h, "url": url, "display_name": og})])


async def dogster_intel(client: Client, seed: str) -> ModuleResult:
    """Dogster.com dog community user profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://www.dogster.com/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Dogster", " - Dogster")
    if not og:
        return ModuleResult()
    url = f"https://www.dogster.com/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="dogster_intel", title=f"Dogster: {og}", url=url, snippet=f"Dogster: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "dogster_intel", "value": h, "url": url, "display_name": og})])


async def catster_intel(client: Client, seed: str) -> ModuleResult:
    """Catster.com cat community user profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://www.catster.com/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Catster", " - Catster")
    if not og:
        return ModuleResult()
    url = f"https://www.catster.com/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="catster_intel", title=f"Catster: {og}", url=url, snippet=f"Catster: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "catster_intel", "value": h, "url": url, "display_name": og})])


async def purina_intel(client: Client, seed: str) -> ModuleResult:
    """Purina.com pet care author profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://www.purina.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Purina", " - Purina")
    if not og:
        return ModuleResult()
    url = f"https://www.purina.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="purina_intel", title=f"Purina: {og}", url=url, snippet=f"Purina: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "purina_intel", "value": h, "url": url, "display_name": og})])


async def vetstreet_intel(client: Client, seed: str) -> ModuleResult:
    """VetStreet.com veterinary author profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://www.vetstreet.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | VetStreet", " - VetStreet", " | Vetstreet", " - Vetstreet")
    if not og:
        return ModuleResult()
    url = f"https://www.vetstreet.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="vetstreet_intel", title=f"VetStreet: {og}", url=url, snippet=f"VetStreet: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "vetstreet_intel", "value": h, "url": url, "display_name": og})])


async def petmd_intel(client: Client, seed: str) -> ModuleResult:
    """PetMD.com veterinary author profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://www.petmd.com/author/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | PetMD", " - PetMD")
    if not og:
        return ModuleResult()
    url = f"https://www.petmd.com/author/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="petmd_intel", title=f"PetMD: {og}", url=url, snippet=f"PetMD: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "petmd_intel", "value": h, "url": url, "display_name": og})])


async def iheartcats_intel(client: Client, seed: str) -> ModuleResult:
    """iHeartCats.com blogger/author profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://iheartcats.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | iHeartCats.com", " - iHeartCats.com", " | iHeartCats", " - iHeartCats")
    if not og:
        return ModuleResult()
    url = f"https://iheartcats.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="iheartcats_intel", title=f"iHeartCats: {og}", url=url, snippet=f"iHeartCats: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "iheartcats_intel", "value": h, "url": url, "display_name": og})])


async def iheartdogs_intel(client: Client, seed: str) -> ModuleResult:
    """iHeartDogs.com blogger/author profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://iheartdogs.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | iHeartDogs.com", " - iHeartDogs.com", " | iHeartDogs", " - iHeartDogs")
    if not og:
        return ModuleResult()
    url = f"https://iheartdogs.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="iheartdogs_intel", title=f"iHeartDogs: {og}", url=url, snippet=f"iHeartDogs: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "iheartdogs_intel", "value": h, "url": url, "display_name": og})])


async def barkpost_intel(client: Client, seed: str) -> ModuleResult:
    """BarkPost.com dog content author profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://barkpost.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | BarkPost", " - BarkPost")
    if not og:
        return ModuleResult()
    url = f"https://barkpost.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="barkpost_intel", title=f"BarkPost: {og}", url=url, snippet=f"BarkPost: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "barkpost_intel", "value": h, "url": url, "display_name": og})])


async def rover_intel(client: Client, seed: str) -> ModuleResult:
    """Rover.com pet sitter profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://www.rover.com/sitters/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Rover")
    if not og:
        return ModuleResult()
    url = f"https://www.rover.com/sitters/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="rover_intel", title=f"Rover: {og}", url=url, snippet=f"Rover: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "rover_intel", "value": h, "url": url, "display_name": og})])


async def wag_intel(client: Client, seed: str) -> ModuleResult:
    """Wag! dog walker/sitter profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://wagwalking.com/sitter/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Wag!", " - Wag!", " | Wag", " - Wag")
    if not og:
        return ModuleResult()
    url = f"https://wagwalking.com/sitter/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="wag_intel", title=f"Wag: {og}", url=url, snippet=f"Wag: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "wag_intel", "value": h, "url": url, "display_name": og})])


async def birdwatchingdaily_intel(client: Client, seed: str) -> ModuleResult:
    """Bird Watching Daily author profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://www.birdwatchingdaily.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Bird Watching Daily", " - Bird Watching Daily")
    if not og:
        return ModuleResult()
    url = f"https://www.birdwatchingdaily.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="birdwatchingdaily_intel", title=f"Bird Watching Daily: {og}", url=url, snippet=f"Bird Watching Daily: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "birdwatchingdaily_intel", "value": h, "url": url, "display_name": og})])


async def xeno_canto_intel(client: Client, seed: str) -> ModuleResult:
    """Xeno-canto bird sound contributor profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://xeno-canto.org/contributor/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | xeno-canto", " - xeno-canto", " | Xeno-canto", " - Xeno-canto")
    if not og:
        return ModuleResult()
    url = f"https://xeno-canto.org/contributor/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="xeno_canto_intel", title=f"Xeno-canto: {og}", url=url, snippet=f"Xeno-canto: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "xeno_canto_intel", "value": h, "url": url, "display_name": og})])


async def ebird_intel(client: Client, seed: str) -> ModuleResult:
    """eBird bird observation profile."""
    h = _h(seed)
    try:
        r = await client.get(f"https://ebird.org/profile/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | eBird", " - eBird")
    if not og:
        return ModuleResult()
    url = f"https://ebird.org/profile/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="ebird_intel", title=f"eBird: {og}", url=url, snippet=f"eBird: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "ebird_intel", "value": h, "url": url, "display_name": og})])


async def inaturalist_deep_intel(client: Client, seed: str) -> ModuleResult:
    """iNaturalist naturalist profile via JSON API."""
    h = _h(seed)
    try:
        r = await client.get(f"https://www.inaturalist.org/people/{h}.json", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200:
        return ModuleResult()
    try:
        d = r.json()
    except Exception:
        return ModuleResult()
    if not d or not isinstance(d, dict):
        return ModuleResult()
    name = d.get("name") or d.get("login")
    if not name:
        return ModuleResult()
    url = f"https://www.inaturalist.org/people/{h}"
    snippet = f"iNaturalist: {name}"
    return ModuleResult(findings=[Finding(kind="account", source="inaturalist_deep_intel", title=f"iNaturalist: {name}", url=url, snippet=snippet, evidence="profile_page", tier=1, data={"class": "account", "platform": "inaturalist_deep_intel", "value": h, "url": url, "display_name": name, "login": d.get("login", h)})])
