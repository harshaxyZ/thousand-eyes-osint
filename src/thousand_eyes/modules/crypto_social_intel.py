"""Crypto trading, NFT, and Web3 social community platform arms."""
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


async def binance_intel(client: Client, seed: str) -> ModuleResult:
    """Binance social feed profile."""
    h = _h(seed)
    url = f"https://www.binance.com/en/feed/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Binance", " - Binance")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="binance_intel", title=f"Binance: {og}", url=url, snippet=f"Binance feed profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "binance", "value": h, "url": url, "display_name": og})])


async def coinbase_intel(client: Client, seed: str) -> ModuleResult:
    """Coinbase social profile."""
    h = _h(seed)
    url = f"https://www.coinbase.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Coinbase", " - Coinbase")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="coinbase_intel", title=f"Coinbase: {og}", url=url, snippet=f"Coinbase profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "coinbase", "value": h, "url": url, "display_name": og})])


async def kraken_intel(client: Client, seed: str) -> ModuleResult:
    """Kraken community profile."""
    h = _h(seed)
    url = f"https://www.kraken.com/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Kraken", " - Kraken")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="kraken_intel", title=f"Kraken: {og}", url=url, snippet=f"Kraken community: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "kraken", "value": h, "url": url, "display_name": og})])


async def bitfinex_intel(client: Client, seed: str) -> ModuleResult:
    """Bitfinex trader profile."""
    h = _h(seed)
    url = f"https://www.bitfinex.com/profiles/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Bitfinex", " - Bitfinex")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="bitfinex_intel", title=f"Bitfinex: {og}", url=url, snippet=f"Bitfinex trader: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "bitfinex", "value": h, "url": url, "display_name": og})])


async def kucoin_intel(client: Client, seed: str) -> ModuleResult:
    """KuCoin community referral profile."""
    h = _h(seed)
    url = f"https://www.kucoin.com/r/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | KuCoin", " - KuCoin")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="kucoin_intel", title=f"KuCoin: {og}", url=url, snippet=f"KuCoin community: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "kucoin", "value": h, "url": url, "display_name": og})])


async def crypto_twitter_intel(client: Client, seed: str) -> ModuleResult:
    """CryptoTwitter presence via Twitter/X profile."""
    h = _h(seed)
    url = f"https://twitter.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " / X")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="crypto_twitter_intel", title=f"CryptoTwitter: {og}", url=url, snippet=f"Twitter/X crypto profile: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "twitter", "value": h, "url": url, "display_name": og})])


async def debank_intel(client: Client, seed: str) -> ModuleResult:
    """DeBank DeFi portfolio — JSON API for wallet description."""
    h = _h(seed)
    url = f"https://api.debank.com/user?id={h}"
    try:
        data = await client.get_json(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if not isinstance(data, dict):
        return ModuleResult()
    user = data.get("data", {}) or {}
    if isinstance(user, dict):
        desc = user.get("desc") or user.get("bio") or user.get("username") or ""
    else:
        desc = ""
    if not desc:
        return ModuleResult()
    profile_url = f"https://debank.com/profile/{h}"
    return ModuleResult(findings=[Finding(kind="account", source="debank_intel", title=f"DeBank: {desc}", url=profile_url, snippet=f"DeBank DeFi portfolio: {desc}", evidence="api_check", tier=2, data={"class": "account", "platform": "debank", "value": h, "url": profile_url, "display_name": desc})])


async def zerion_intel(client: Client, seed: str) -> ModuleResult:
    """Zerion DeFi wallet overview."""
    h = _h(seed)
    url = f"https://app.zerion.io/{h}/overview"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Zerion", " - Zerion")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="zerion_intel", title=f"Zerion: {og}", url=url, snippet=f"Zerion DeFi wallet: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "zerion", "value": h, "url": url, "display_name": og})])


async def nansen_intel(client: Client, seed: str) -> ModuleResult:
    """Nansen smart money wallet profile."""
    h = _h(seed)
    url = f"https://app.nansen.ai/wallet/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Nansen", " - Nansen")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="nansen_intel", title=f"Nansen: {og}", url=url, snippet=f"Nansen smart money: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "nansen", "value": h, "url": url, "display_name": og})])


async def dune_intel(client: Client, seed: str) -> ModuleResult:
    """Dune Analytics dashboard profile."""
    h = _h(seed)
    url = f"https://dune.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), f" (@{h}) | Dune", " | Dune", " - Dune")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="dune_intel", title=f"Dune Analytics: {og}", url=url, snippet=f"Dune Analytics: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "dune", "value": h, "url": url, "display_name": og})])


async def flipside_intel(client: Client, seed: str) -> ModuleResult:
    """Flipside Crypto analytics profile."""
    h = _h(seed)
    url = f"https://flipsidecrypto.xyz/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Flipside Crypto", " - Flipside Crypto", " | Flipside", " - Flipside")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="flipside_intel", title=f"Flipside: {og}", url=url, snippet=f"Flipside Crypto: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "flipside", "value": h, "url": url, "display_name": og})])


async def crypto_com_intel(client: Client, seed: str) -> ModuleResult:
    """Crypto.com DeFi user profile."""
    h = _h(seed)
    url = f"https://crypto.com/en/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Crypto.com", " - Crypto.com")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="crypto_com_intel", title=f"Crypto.com: {og}", url=url, snippet=f"Crypto.com DeFi: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "crypto_com", "value": h, "url": url, "display_name": og})])


async def huobi_intel(client: Client, seed: str) -> ModuleResult:
    """Huobi/HTX community user profile."""
    h = _h(seed)
    url = f"https://www.htx.com/en-us/u/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | HTX", " - HTX", " | Huobi", " - Huobi")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="huobi_intel", title=f"Huobi/HTX: {og}", url=url, snippet=f"Huobi community: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "huobi", "value": h, "url": url, "display_name": og})])


async def bybit_intel(client: Client, seed: str) -> ModuleResult:
    """Bybit trader community profile."""
    h = _h(seed)
    url = f"https://www.bybit.com/en/people/{h}/"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | Bybit", " - Bybit")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="bybit_intel", title=f"Bybit: {og}", url=url, snippet=f"Bybit trader: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "bybit", "value": h, "url": url, "display_name": og})])


async def okx_intel(client: Client, seed: str) -> ModuleResult:
    """OKX Web3 social profile."""
    h = _h(seed)
    url = f"https://www.okx.com/web3/{h}"
    try:
        r = await client.get(url, headers=_UA)
    except Exception:
        return ModuleResult()
    if r.status_code != 200 or len(r.text) < 500:
        return ModuleResult()
    og = _strip(_og(r.text), " | OKX", " - OKX")
    if not og:
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="account", source="okx_intel", title=f"OKX: {og}", url=url, snippet=f"OKX Web3: {og}", evidence="profile_page", tier=2, data={"class": "account", "platform": "okx", "value": h, "url": url, "display_name": og})])
