"""Photo sharing and photography community platform arms."""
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

async def fivehundredpx_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://500px.com/p/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | 500px", " - 500px", " on 500px")
    if not og: return ModuleResult()
    url = f"https://500px.com/p/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="fivehundredpx_intel", title=f"500px: {og}", url=url, snippet=f"500px: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"fivehundredpx_intel","value":h,"url":url,"display_name":og})])

async def flickr_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.flickr.com/people/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Flickr", " - Flickr", " on Flickr")
    if not og: return ModuleResult()
    url = f"https://www.flickr.com/people/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="flickr_deep_intel", title=f"Flickr: {og}", url=url, snippet=f"Flickr: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"flickr_deep_intel","value":h,"url":url,"display_name":og})])

async def smugmug_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.smugmug.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | SmugMug", " - SmugMug", " on SmugMug")
    if not og: return ModuleResult()
    url = f"https://www.smugmug.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="smugmug_intel", title=f"SmugMug: {og}", url=url, snippet=f"SmugMug: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"smugmug_intel","value":h,"url":url,"display_name":og})])

async def zenfolio_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://zenfolio.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Zenfolio", " - Zenfolio", " on Zenfolio")
    if not og: return ModuleResult()
    url = f"https://zenfolio.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="zenfolio_intel", title=f"Zenfolio: {og}", url=url, snippet=f"Zenfolio: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"zenfolio_intel","value":h,"url":url,"display_name":og})])

async def photo_net_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.photo.net/forums/member/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Photo.net", " - Photo.net", " on Photo.net")
    if not og: return ModuleResult()
    url = f"https://www.photo.net/forums/member/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="photo_net_intel", title=f"Photo.net: {og}", url=url, snippet=f"Photo.net: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"photo_net_intel","value":h,"url":url,"display_name":og})])

async def onex_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://1x.com/member/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | 1X", " - 1X", " on 1X")
    if not og: return ModuleResult()
    url = f"https://1x.com/member/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="onex_intel", title=f"1X: {og}", url=url, snippet=f"1X: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"onex_intel","value":h,"url":url,"display_name":og})])

async def gurushots_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://gurushots.com/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | GuruShots", " - GuruShots", " on GuruShots")
    if not og: return ModuleResult()
    url = f"https://gurushots.com/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="gurushots_intel", title=f"GuruShots: {og}", url=url, snippet=f"GuruShots: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"gurushots_intel","value":h,"url":url,"display_name":og})])

async def lomography_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.lomography.com/homes/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Lomography", " - Lomography", " on Lomography")
    if not og: return ModuleResult()
    url = f"https://www.lomography.com/homes/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="lomography_intel", title=f"Lomography: {og}", url=url, snippet=f"Lomography: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"lomography_intel","value":h,"url":url,"display_name":og})])

async def dpreview_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.dpreview.com/members/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | DPReview", " - DPReview", " on DPReview")
    if not og: return ModuleResult()
    url = f"https://www.dpreview.com/members/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="dpreview_intel", title=f"DPReview: {og}", url=url, snippet=f"DPReview: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"dpreview_intel","value":h,"url":url,"display_name":og})])

async def photographytalk_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.photographytalk.com/members/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | PhotographyTalk", " - PhotographyTalk", " on PhotographyTalk")
    if not og: return ModuleResult()
    url = f"https://www.photographytalk.com/members/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="photographytalk_intel", title=f"PhotographyTalk: {og}", url=url, snippet=f"PhotographyTalk: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"photographytalk_intel","value":h,"url":url,"display_name":og})])

async def digitalrev_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://digitalrev.com/profiles/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | DigitalRev", " - DigitalRev", " on DigitalRev")
    if not og: return ModuleResult()
    url = f"https://digitalrev.com/profiles/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="digitalrev_intel", title=f"DigitalRev: {og}", url=url, snippet=f"DigitalRev: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"digitalrev_intel","value":h,"url":url,"display_name":og})])

async def pixelz_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://pixelz.com/portfolio/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Pixelz", " - Pixelz", " on Pixelz")
    if not og: return ModuleResult()
    url = f"https://pixelz.com/portfolio/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="pixelz_intel", title=f"Pixelz: {og}", url=url, snippet=f"Pixelz: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"pixelz_intel","value":h,"url":url,"display_name":og})])

async def gopro_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://community.gopro.com/s/profile/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | GoPro", " - GoPro", " on GoPro")
    if not og: return ModuleResult()
    url = f"https://community.gopro.com/s/profile/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="gopro_intel", title=f"GoPro: {og}", url=url, snippet=f"GoPro: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"gopro_intel","value":h,"url":url,"display_name":og})])

async def dji_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.skypixel.com/users/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | DJI SkyPixel", " - DJI SkyPixel", " on DJI SkyPixel")
    if not og: return ModuleResult()
    url = f"https://www.skypixel.com/users/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="dji_intel", title=f"DJI SkyPixel: {og}", url=url, snippet=f"DJI SkyPixel: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"dji_intel","value":h,"url":url,"display_name":og})])

async def natgeo_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.nationalgeographic.com/author/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Nat Geo", " - Nat Geo", " on Nat Geo")
    if not og: return ModuleResult()
    url = f"https://www.nationalgeographic.com/author/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="natgeo_intel", title=f"Nat Geo: {og}", url=url, snippet=f"Nat Geo: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"natgeo_intel","value":h,"url":url,"display_name":og})])


async def photo_sharing_intel(client: Client, seed: str) -> ModuleResult:
    return await flickr_deep_intel(client, seed)
