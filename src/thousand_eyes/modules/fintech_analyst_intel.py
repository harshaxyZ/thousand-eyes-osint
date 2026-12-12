"""Finance, investing, trading, and fintech analyst community arms."""

from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

def _h(seed: str) -> str:
    return seed.split("@")[0].lower() if "@" in seed else seed.lower()

def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])', html, re.I)
    return (m.group(1) or m.group(2) or "").strip() if m else ""

def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title

async def seeking_alpha_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://seekingalpha.com/author/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " | Seeking Alpha", " - Seeking Alpha")
        if not og: return ModuleResult()
        url = f"https://seekingalpha.com/author/{h}"
        return ModuleResult(findings=[Finding(kind="account", source="seeking_alpha_intel", title=f"Seeking Alpha: {og}", url=url, snippet=f"Seeking Alpha analyst: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "seeking_alpha", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

async def motley_fool_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://www.fool.com/author/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " | The Motley Fool", " - The Motley Fool")
        if not og: return ModuleResult()
        url = f"https://www.fool.com/author/{h}/"
        return ModuleResult(findings=[Finding(kind="account", source="motley_fool_intel", title=f"Motley Fool: {og}", url=url, snippet=f"Motley Fool: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "motley_fool", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

async def investopedia_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://www.investopedia.com/contributors/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " | Investopedia", " - Investopedia")
        if not og: return ModuleResult()
        url = f"https://www.investopedia.com/contributors/{h}/"
        return ModuleResult(findings=[Finding(kind="account", source="investopedia_intel", title=f"Investopedia: {og}", url=url, snippet=f"Investopedia: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "investopedia", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

async def tradingview_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://www.tradingview.com/u/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " — TradingView", " | TradingView")
        if not og: return ModuleResult()
        url = f"https://www.tradingview.com/u/{h}/"
        return ModuleResult(findings=[Finding(kind="account", source="tradingview_deep_intel", title=f"TradingView: {og}", url=url, snippet=f"TradingView trader: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "tradingview", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

async def stocktwits_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://api.stocktwits.com/api/2/users/show.json?username={h}", headers={"Accept": "application/json", **_UA})
        if r.status_code != 200: return ModuleResult()
        d = r.json() or {}
        user = d.get("user") or {}
        name = user.get("name") or h
        username = user.get("username") or h
        followers = user.get("followers") or 0
        url = f"https://stocktwits.com/{username}"
        snippet = f"StockTwits: {name or username}"
        if followers: snippet += f" — {followers:,} followers"
        return ModuleResult(findings=[Finding(kind="account", source="stocktwits_intel", title=f"StockTwits: {name or username}", url=url, snippet=snippet, evidence="profile_page", tier=1, data={"class": "account", "platform": "stocktwits", "value": h, "url": url, "display_name": name or username, "followers": followers})])
    except Exception:
        return ModuleResult()

async def marketwatch_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://www.marketwatch.com/author/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " | MarketWatch", " - MarketWatch")
        if not og: return ModuleResult()
        url = f"https://www.marketwatch.com/author/{h}/"
        return ModuleResult(findings=[Finding(kind="account", source="marketwatch_intel", title=f"MarketWatch: {og}", url=url, snippet=f"MarketWatch: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "marketwatch", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

async def coingecko_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://api.coingecko.com/api/v3/exchanges/{h}", headers={"Accept": "application/json", **_UA})
        if r.status_code != 200: return ModuleResult()
        d = r.json() or {}
        name = d.get("name") or h
        country = d.get("country") or ""
        trust_score = d.get("trust_score") or ""
        url_field = d.get("url") or f"https://www.coingecko.com/en/exchanges/{h}"
        snippet = f"CoinGecko: {name}"
        if country: snippet += f" / {country}"
        return ModuleResult(findings=[Finding(kind="account", source="coingecko_deep_intel", title=f"CoinGecko: {name}", url=url_field, snippet=snippet, evidence="profile_page", tier=1, data={"class": "account", "platform": "coingecko", "value": h, "url": url_field, "display_name": name, "country": country})])
    except Exception:
        return ModuleResult()

async def coinmarketcap_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://coinmarketcap.com/community/profile/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " | CoinMarketCap", " - CoinMarketCap")
        if not og: return ModuleResult()
        url = f"https://coinmarketcap.com/community/profile/{h}/"
        return ModuleResult(findings=[Finding(kind="account", source="coinmarketcap_intel", title=f"CoinMarketCap: {og}", url=url, snippet=f"CoinMarketCap: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "coinmarketcap", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

async def messari_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://messari.io/analyst/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " | Messari", " - Messari")
        if not og: return ModuleResult()
        url = f"https://messari.io/analyst/{h}"
        return ModuleResult(findings=[Finding(kind="account", source="messari_intel", title=f"Messari: {og}", url=url, snippet=f"Messari crypto analyst: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "messari", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

async def morning_star_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://www.morningstar.com/authors/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " | Morningstar", " - Morningstar")
        if not og: return ModuleResult()
        url = f"https://www.morningstar.com/authors/{h}"
        return ModuleResult(findings=[Finding(kind="account", source="morning_star_intel", title=f"Morningstar: {og}", url=url, snippet=f"Morningstar: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "morningstar", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

async def bloomberg_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://www.bloomberg.com/authors/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " | Bloomberg", " - Bloomberg")
        if not og: return ModuleResult()
        url = f"https://www.bloomberg.com/authors/{h}"
        return ModuleResult(findings=[Finding(kind="account", source="bloomberg_intel", title=f"Bloomberg: {og}", url=url, snippet=f"Bloomberg: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "bloomberg", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

async def forbes_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://www.forbes.com/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " | Forbes", " - Forbes")
        if not og: return ModuleResult()
        url = f"https://www.forbes.com/{h}/"
        return ModuleResult(findings=[Finding(kind="account", source="forbes_intel", title=f"Forbes: {og}", url=url, snippet=f"Forbes: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "forbes", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

async def yahoo_finance_intel(client: Client, seed: str) -> ModuleResult:
    try:
        h = _h(seed)
        r = await client.get(f"https://finance.yahoo.com/author/{h}/", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        og = _strip(_og(r.text), " | Yahoo Finance", " - Yahoo Finance")
        if not og: return ModuleResult()
        url = f"https://finance.yahoo.com/author/{h}/"
        return ModuleResult(findings=[Finding(kind="account", source="yahoo_finance_intel", title=f"Yahoo Finance: {og}", url=url, snippet=f"Yahoo Finance: {og}", evidence="profile_page", tier=1, data={"class": "account", "platform": "yahoo_finance", "value": h, "url": url, "display_name": og})])
    except Exception:
        return ModuleResult()

