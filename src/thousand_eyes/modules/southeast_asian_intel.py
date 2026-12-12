"""Southeast Asian digital platform arms (Vietnam, Thailand, Indonesia, Philippines, Malaysia, Singapore)."""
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


async def tokopedia_intel(client: Client, seed: str) -> ModuleResult:
    """Tokopedia Indonesia seller profile."""
    h = _h(seed)
    url = f"https://www.tokopedia.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Tokopedia", " | Tokopedia")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="tokopedia_intel", title=f"Tokopedia: {og}", url=url, snippet=f"Tokopedia seller: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "tokopedia", "value": h, "url": url, "display_name": og})])


async def bukalapak_intel(client: Client, seed: str) -> ModuleResult:
    """Bukalapak Indonesia seller profile."""
    h = _h(seed)
    url = f"https://www.bukalapak.com/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Bukalapak", " | Bukalapak")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="bukalapak_intel", title=f"Bukalapak: {og}", url=url, snippet=f"Bukalapak seller: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "bukalapak", "value": h, "url": url, "display_name": og})])


async def shopee_intel(client: Client, seed: str) -> ModuleResult:
    """Shopee SEA seller profile."""
    h = _h(seed)
    url = f"https://shopee.sg/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Shopee", " | Shopee")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="shopee_intel", title=f"Shopee: {og}", url=url, snippet=f"Shopee seller: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "shopee", "value": h, "url": url, "display_name": og})])


async def lazada_intel(client: Client, seed: str) -> ModuleResult:
    """Lazada SEA seller profile."""
    h = _h(seed)
    url = f"https://www.lazada.sg/shop/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Lazada", " | Lazada")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="lazada_intel", title=f"Lazada: {og}", url=url, snippet=f"Lazada seller: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "lazada", "value": h, "url": url, "display_name": og})])


async def carousell_intel(client: Client, seed: str) -> ModuleResult:
    """Carousell SEA classifieds profile."""
    h = _h(seed)
    url = f"https://www.carousell.sg/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Carousell", " | Carousell")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="carousell_intel", title=f"Carousell: {og}", url=url, snippet=f"Carousell profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "carousell", "value": h, "url": url, "display_name": og})])


async def kaskus_intel(client: Client, seed: str) -> ModuleResult:
    """Kaskus Indonesia forum profile."""
    h = _h(seed)
    url = f"https://www.kaskus.co.id/account/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - KASKUS", " | KASKUS", " - Kaskus", " | Kaskus")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="kaskus_intel", title=f"Kaskus: {og}", url=url, snippet=f"Kaskus forum: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "kaskus", "value": h, "url": url, "display_name": og})])


async def loket_intel(client: Client, seed: str) -> ModuleResult:
    """Loket.com Indonesia events organizer profile."""
    h = _h(seed)
    url = f"https://loket.com/organizer/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Loket.com", " | Loket.com", " - Loket", " | Loket")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="loket_intel", title=f"Loket: {og}", url=url, snippet=f"Loket organizer: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "loket", "value": h, "url": url, "display_name": og})])


async def grab_intel(client: Client, seed: str) -> ModuleResult:
    """GrabFood merchant profile."""
    h = _h(seed)
    url = f"https://www.grab.com/sg/merchant/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Grab", " | Grab")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="grab_intel", title=f"Grab: {og}", url=url, snippet=f"GrabFood merchant: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "grab", "value": h, "url": url, "display_name": og})])


async def foodpanda_intel(client: Client, seed: str) -> ModuleResult:
    """Foodpanda restaurant profile."""
    h = _h(seed)
    url = f"https://www.foodpanda.com.my/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - foodpanda", " | foodpanda", " - Foodpanda", " | Foodpanda")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="foodpanda_intel", title=f"Foodpanda: {og}", url=url, snippet=f"Foodpanda restaurant: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "foodpanda", "value": h, "url": url, "display_name": og})])


async def mudah_intel(client: Client, seed: str) -> ModuleResult:
    """Mudah.my Malaysia classifieds seller profile."""
    h = _h(seed)
    url = f"https://www.mudah.my/seller/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Mudah.my", " | Mudah.my", " - Mudah", " | Mudah")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="mudah_intel", title=f"Mudah: {og}", url=url, snippet=f"Mudah.my seller: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "mudah", "value": h, "url": url, "display_name": og})])


async def iproperty_intel(client: Client, seed: str) -> ModuleResult:
    """iProperty Malaysia real estate agent profile."""
    h = _h(seed)
    url = f"https://www.iproperty.com.my/agent/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - iProperty.com.my", " | iProperty.com.my", " - iProperty", " | iProperty")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="iproperty_intel", title=f"iProperty: {og}", url=url, snippet=f"iProperty agent: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "iproperty", "value": h, "url": url, "display_name": og})])


async def pantip_intel(client: Client, seed: str) -> ModuleResult:
    """Pantip.com Thailand forum profile."""
    h = _h(seed)
    url = f"https://pantip.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Pantip", " | Pantip")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="pantip_intel", title=f"Pantip: {og}", url=url, snippet=f"Pantip forum: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "pantip", "value": h, "url": url, "display_name": og})])


async def wongnai_intel(client: Client, seed: str) -> ModuleResult:
    """Wongnai Thailand food review profile."""
    h = _h(seed)
    url = f"https://www.wongnai.com/p/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Wongnai", " | Wongnai")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="wongnai_intel", title=f"Wongnai: {og}", url=url, snippet=f"Wongnai food: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "wongnai", "value": h, "url": url, "display_name": og})])


async def tiki_vn_intel(client: Client, seed: str) -> ModuleResult:
    """Tiki Vietnam e-commerce seller profile."""
    h = _h(seed)
    url = f"https://tiki.vn/khuyen-mai/{h}.html"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Tiki", " | Tiki")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="tiki_vn_intel", title=f"Tiki: {og}", url=url, snippet=f"Tiki Vietnam: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "tiki_vn", "value": h, "url": url, "display_name": og})])


async def sendo_intel(client: Client, seed: str) -> ModuleResult:
    """Sendo Vietnam marketplace seller profile."""
    h = _h(seed)
    url = f"https://www.sendo.vn/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " - Sendo", " | Sendo")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="sendo_intel", title=f"Sendo: {og}", url=url, snippet=f"Sendo marketplace: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "sendo", "value": h, "url": url, "display_name": og})])
