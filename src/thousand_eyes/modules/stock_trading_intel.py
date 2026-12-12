"""Stock trading and investing platform intelligence.

Retail investment, trading, and financial platform profiles.

Sources:
  Robinhood, eToro, TradingView, StockTwits, Seeking Alpha, Motley Fool,
  Zacks, FinViz, M1 Finance, Wealthsimple, Betterment, Fundrise,
  AngelList investor, Carta, Sharesies — all public HTML or JSON.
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


async def robinhood_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Robinhood public profile detection."""
        h = _h(seed)
        r = await client.get(f"https://robinhood.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Robinhood", "| Robinhood")
        if not title:
            return ModuleResult()
        url = f"https://robinhood.com/{h}"
        snippet = f"Robinhood: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="robinhood_intel",
            title=f"Robinhood: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "robinhood", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def etoro_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """eToro trader profile via JSON API."""
        h = _h(seed)
        r = await client.get(
            f"https://www.etoro.com/api/logininfo/v1.1/users/{h}",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        username = d.get("username") or h
        real_name = d.get("fullName") or d.get("name") or ""
        gain = d.get("gain") or 0
        copiers = d.get("copiers") or 0
        url = f"https://www.etoro.com/people/{h}"
        snippet = f"eToro: @{username}"
        if real_name:
            snippet += f" ({real_name})"
        if copiers:
            snippet += f" — {copiers} copiers"
        if gain:
            snippet += f", {gain:.1f}% gain"
        return ModuleResult(findings=[Finding(
            kind="account", source="etoro_intel",
            title=f"eToro: {username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "etoro", "value": h, "url": url,
                  "real_name": real_name, "copiers": copiers, "gain": gain},
        )])
    except Exception:
        return ModuleResult()

async def tradingview_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """TradingView profile og:title + published charts."""
        h = _h(seed)
        r = await client.get(
            f"https://www.tradingview.com/u/{h}/#published-charts",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " — TradingView", "— TradingView", " | TradingView", "| TradingView")
        if not title:
            return ModuleResult()
        url = f"https://www.tradingview.com/u/{h}/"
        snippet = f"TradingView: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="tradingview_intel",
            title=f"TradingView: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "tradingview", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def stocktwits_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """StockTwits JSON API: real username, followers, watchlist."""
        h = _h(seed)
        r = await client.get(
            f"https://api.stocktwits.com/api/2/users/show.json?username={h}",
            headers={"Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if d.get("response", {}).get("status") != 200:
            return ModuleResult()
        user = d.get("user") or {}
        username = user.get("username") or h
        name = user.get("name") or ""
        followers = user.get("followers") or 0
        following = user.get("following") or 0
        watchlist = user.get("watchlist_stocks_count") or 0
        url = f"https://stocktwits.com/{username}"
        snippet = f"StockTwits: @{username}"
        if name:
            snippet += f" ({name})"
        if followers:
            snippet += f" — {followers} followers"
        if watchlist:
            snippet += f", watching {watchlist} stocks"
        return ModuleResult(findings=[Finding(
            kind="account", source="stocktwits_intel",
            title=f"StockTwits: {username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "stocktwits", "value": h,
                  "url": url, "display_name": username, "real_name": name,
                  "followers": followers, "watchlist": watchlist},
        )])
    except Exception:
        return ModuleResult()

async def seeking_alpha_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Seeking Alpha contributor/user profile."""
        h = _h(seed)
        r = await client.get(f"https://seekingalpha.com/user/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Seeking Alpha", "| Seeking Alpha")
        if not title:
            return ModuleResult()
        url = f"https://seekingalpha.com/user/{h}"
        snippet = f"Seeking Alpha: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="seeking_alpha_intel",
            title=f"Seeking Alpha: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "seeking_alpha", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def motley_fool_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Motley Fool author/contributor profile."""
        h = _h(seed)
        r = await client.get(f"https://www.fool.com/author/{h}/", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | The Motley Fool", "| The Motley Fool", " - The Motley Fool")
        if not title:
            return ModuleResult()
        url = f"https://www.fool.com/author/{h}/"
        snippet = f"Motley Fool author: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="motley_fool_intel",
            title=f"Motley Fool: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "motley_fool", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def zacks_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Zacks research profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.zacks.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Zacks", "| Zacks")
        if not title:
            return ModuleResult()
        url = f"https://www.zacks.com/{h}"
        snippet = f"Zacks: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="zacks_intel",
            title=f"Zacks: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zacks", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def finviz_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """FinViz portfolio user page detection."""
        h = _h(seed)
        r = await client.get(f"https://finviz.com/portfolio/users/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | FinViz", "| FinViz", " - FinViz")
        if not title:
            return ModuleResult()
        url = f"https://finviz.com/portfolio/users/{h}"
        snippet = f"FinViz: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="finviz_intel",
            title=f"FinViz: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "finviz", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def m1_finance_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """M1 Finance profile detection."""
        h = _h(seed)
        r = await client.get(f"https://m1.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | M1", "| M1")
        if not title:
            return ModuleResult()
        url = f"https://m1.com/{h}"
        snippet = f"M1 Finance: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="m1_finance_intel",
            title=f"M1 Finance: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "m1_finance", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def wealthsimple_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Wealthsimple profile detection."""
        h = _h(seed)
        r = await client.get(f"https://my.wealthsimple.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Wealthsimple", "| Wealthsimple")
        if not title:
            return ModuleResult()
        url = f"https://my.wealthsimple.com/{h}"
        snippet = f"Wealthsimple: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="wealthsimple_intel",
            title=f"Wealthsimple: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "wealthsimple", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def betterment_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Betterment profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.betterment.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Betterment", "| Betterment")
        if not title:
            return ModuleResult()
        url = f"https://www.betterment.com/{h}"
        snippet = f"Betterment: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="betterment_intel",
            title=f"Betterment: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "betterment", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def fundrise_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Fundrise real estate investor profile detection."""
        h = _h(seed)
        r = await client.get(f"https://fundrise.com/investors/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Fundrise", "| Fundrise")
        if not title:
            return ModuleResult()
        url = f"https://fundrise.com/investors/{h}"
        snippet = f"Fundrise: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="fundrise_intel",
            title=f"Fundrise: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "fundrise", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def angel_investing_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """AngelList investor profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.angellist.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | AngelList", "| AngelList", " - AngelList")
        if not title:
            return ModuleResult()
        url = f"https://www.angellist.com/{h}"
        snippet = f"AngelList investor: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="angel_investing_intel",
            title=f"AngelList: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "angellist", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def carta_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Carta equity management profile detection."""
        h = _h(seed)
        r = await client.get(f"https://app.carta.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Carta", "| Carta")
        if not title:
            return ModuleResult()
        url = f"https://app.carta.com/{h}"
        snippet = f"Carta: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="carta_intel",
            title=f"Carta: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "carta", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def sharesies_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Sharesies NZ/AU investing profile detection."""
        h = _h(seed)
        r = await client.get(f"https://app.sharesies.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Sharesies", "| Sharesies")
        if not title:
            return ModuleResult()
        url = f"https://app.sharesies.com/{h}"
        snippet = f"Sharesies: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="sharesies_intel",
            title=f"Sharesies: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "sharesies", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

