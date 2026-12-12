"""Food, cooking, recipe, and restaurant platform arms."""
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

async def allrecipes_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.allrecipes.com/cook/{h}/", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Allrecipes", " - Allrecipes")
    if not og: return ModuleResult()
    url = f"https://www.allrecipes.com/cook/{h}/"
    return ModuleResult(findings=[Finding(kind="account", source="allrecipes_intel", title=f"Allrecipes: {og}", url=url, snippet=f"Allrecipes: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"allrecipes_intel","value":h,"url":url,"display_name":og})])

async def food_com_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.food.com/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Food.com", " - Food.com")
    if not og: return ModuleResult()
    url = f"https://www.food.com/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="food_com_intel", title=f"Food.com: {og}", url=url, snippet=f"Food.com: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"food_com_intel","value":h,"url":url,"display_name":og})])

async def epicurious_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.epicurious.com/contributors/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Epicurious", " - Epicurious")
    if not og: return ModuleResult()
    url = f"https://www.epicurious.com/contributors/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="epicurious_intel", title=f"Epicurious: {og}", url=url, snippet=f"Epicurious: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"epicurious_intel","value":h,"url":url,"display_name":og})])

async def seriouseats_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.seriouseats.com/authors/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Serious Eats", " - Serious Eats")
    if not og: return ModuleResult()
    url = f"https://www.seriouseats.com/authors/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="seriouseats_intel", title=f"Serious Eats: {og}", url=url, snippet=f"Serious Eats: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"seriouseats_intel","value":h,"url":url,"display_name":og})])

async def bon_appetit_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.bonappetit.com/contributor/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Bon Appétit", " - Bon Appétit")
    if not og: return ModuleResult()
    url = f"https://www.bonappetit.com/contributor/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="bon_appetit_intel", title=f"Bon Appétit: {og}", url=url, snippet=f"Bon Appétit: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"bon_appetit_intel","value":h,"url":url,"display_name":og})])

async def food_network_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.foodnetwork.com/profiles/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Food Network", " - Food Network")
    if not og: return ModuleResult()
    url = f"https://www.foodnetwork.com/profiles/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="food_network_intel", title=f"Food Network: {og}", url=url, snippet=f"Food Network: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"food_network_intel","value":h,"url":url,"display_name":og})])

async def tasty_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://tasty.co/profile/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Tasty", " - Tasty")
    if not og: return ModuleResult()
    url = f"https://tasty.co/profile/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="tasty_intel", title=f"Tasty: {og}", url=url, snippet=f"Tasty: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"tasty_intel","value":h,"url":url,"display_name":og})])

async def yummly_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.yummly.com/profile/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Yummly", " - Yummly")
    if not og: return ModuleResult()
    url = f"https://www.yummly.com/profile/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="yummly_intel", title=f"Yummly: {og}", url=url, snippet=f"Yummly: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"yummly_intel","value":h,"url":url,"display_name":og})])

async def cookpad_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://cookpad.com/en/users/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Cookpad", " - Cookpad")
    if not og: return ModuleResult()
    url = f"https://cookpad.com/en/users/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="cookpad_intel", title=f"Cookpad: {og}", url=url, snippet=f"Cookpad: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"cookpad_intel","value":h,"url":url,"display_name":og})])

async def spoonacular_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://spoonacular.com/user/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Spoonacular", " - Spoonacular")
    if not og: return ModuleResult()
    url = f"https://spoonacular.com/user/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="spoonacular_intel", title=f"Spoonacular: {og}", url=url, snippet=f"Spoonacular: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"spoonacular_intel","value":h,"url":url,"display_name":og})])

async def yelp_deep_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.yelp.com/user_details?userid={h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Yelp", " - Yelp")
    if not og: return ModuleResult()
    url = f"https://www.yelp.com/user_details?userid={h}"
    return ModuleResult(findings=[Finding(kind="account", source="yelp_deep_intel", title=f"Yelp: {og}", url=url, snippet=f"Yelp: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"yelp_deep_intel","value":h,"url":url,"display_name":og})])

async def opentable_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.opentable.com/profile/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | OpenTable", " - OpenTable")
    if not og: return ModuleResult()
    url = f"https://www.opentable.com/profile/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="opentable_intel", title=f"OpenTable: {og}", url=url, snippet=f"OpenTable: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"opentable_intel","value":h,"url":url,"display_name":og})])

async def zomato_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.zomato.com/users/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Zomato", " - Zomato")
    if not og: return ModuleResult()
    url = f"https://www.zomato.com/users/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="zomato_intel", title=f"Zomato: {og}", url=url, snippet=f"Zomato: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"zomato_intel","value":h,"url":url,"display_name":og})])

async def tripadvisor_food_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.tripadvisor.com/members/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | TripAdvisor", " - TripAdvisor")
    if not og: return ModuleResult()
    url = f"https://www.tripadvisor.com/members/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="tripadvisor_food_intel", title=f"TripAdvisor: {og}", url=url, snippet=f"TripAdvisor: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"tripadvisor_food_intel","value":h,"url":url,"display_name":og})])

async def vivino_intel(client: Client, seed: str) -> ModuleResult:
    h = _h(seed)
    try:
        r = await client.get(f"https://www.vivino.com/users/{h}", headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
    og = _strip(_og(r.text), " | Vivino", " - Vivino")
    if not og: return ModuleResult()
    url = f"https://www.vivino.com/users/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="vivino_intel", title=f"Vivino: {og}", url=url, snippet=f"Vivino: {og}", evidence="profile_page", tier=2, data={"class":"account","platform":"vivino_intel","value":h,"url":url,"display_name":og})])

# Bundle alias expected by registry
food_cooking_intel = allrecipes_intel
