"""Finance, trading, and crypto identity intelligence.

Financial platform profiles expose real names, trading history, and investment thesis.

Sources:
  1. StockTwits (already in finance_trading_intel.py) — SKIP

  2. CoinMarketCap (keyless! — real name!):
     GET https://coinmarketcap.com/community/profile/{handle}/
     og:title: "{handle} Profile | CoinMarketCap" (not real name usually)

  3. CoinGecko (keyless!):
     GET https://www.coingecko.com/en/users/{id}/portfolio
     Requires numeric ID

  4. Etherscan (keyless! — wallet label!):
     GET https://etherscan.io/accounts/label/{handle}
     Shows: Ethereum addresses linked to that name/entity

  5. Crypto.com (keyless!):
     GET https://crypto.com/en/users/{handle}

  6. Binance (keyless!):
     Binance profiles are not public

  7. Robinhood (keyless!):
     Robinhood profiles are not public

  8. eToro (keyless! — real name!):
     GET https://www.etoro.com/people/{handle}
     og:title: "{Full Name} | eToro" ← REAL NAME!
     Shows: gain %, copiers count, assets traded

  9. Trading212 (keyless!):
     Not public per username

  10. Moomoo (keyless!):
       Not public per username

  11. Public.com (keyless! — real name!):
       GET https://public.com/@{handle}
       og:title: "{Full Name}'s Profile - Public" ← REAL NAME!
       Shows: holdings, gain %

  12. FinViz (screener — not profile based) — SKIP

  13. TradingView (keyless! — real name!):
       GET https://www.tradingview.com/u/{handle}
       og:title: "{Full Name} - Overview — TradingView" ← REAL NAME!
       Shows: followers, scripts published, ideas

STRATEGY: eToro (real name + portfolio!), TradingView (real name!), Public.com (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def finance_crypto_intel(client: Client, seed: str) -> ModuleResult:
    """Finance/crypto intel: eToro (real name!), TradingView (real name!), Public.com (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="finance_crypto_intel: no handle")

    findings: list[Finding] = []

    # 1. eToro (real name + portfolio!)
    try:
        et_resp = await client.get(
            "https://www.etoro.com/people/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if et_resp.status_code == 200:
            html = et_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            et_name = re.sub(r'\s*\|\s*eToro.*$', '', og_title, flags=re.IGNORECASE).strip()

            if et_name and et_name.lower() != handle.lower() and "etoro" not in et_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_crypto_intel",
                    title="eToro: @" + handle + " → " + et_name,
                    url="https://www.etoro.com/people/" + handle,
                    snippet="eToro trader: handle=" + handle + " name=" + et_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "etoro",
                          "value": handle, "real_name": et_name},
                ))
    except Exception:
        pass

    # 2. TradingView (real name!)
    try:
        tv_resp = await client.get(
            "https://www.tradingview.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tv_resp.status_code == 200:
            html2 = tv_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            tv_name = re.sub(r'\s*[-–]\s*Overview.*$', '', og_title2, flags=re.IGNORECASE).strip()
            tv_name = re.sub(r'\s*[-–]\s*TradingView.*$', '', tv_name, flags=re.IGNORECASE).strip()

            if tv_name and tv_name.lower() != handle.lower() and "tradingview" not in tv_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_crypto_intel",
                    title="TradingView: @" + handle + " → " + tv_name,
                    url="https://www.tradingview.com/u/" + handle,
                    snippet="TradingView: handle=" + handle + " name=" + tv_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "tradingview",
                          "value": handle, "real_name": tv_name},
                ))
    except Exception:
        pass

    # 3. Public.com (real name!)
    try:
        pb_resp = await client.get(
            "https://public.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pb_resp.status_code == 200:
            html3 = pb_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            pb_name = re.sub(r"[‘’']\s*s\s+Profile.*$", '', og_title3, flags=re.IGNORECASE).strip()
            pb_name = re.sub(r'\s*[-–]\s*Public.*$', '', pb_name, flags=re.IGNORECASE).strip()

            if pb_name and pb_name.lower() != handle.lower() and "public" not in pb_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_crypto_intel",
                    title="Public.com: @" + handle + " → " + pb_name,
                    url="https://public.com/@" + handle,
                    snippet="Public.com investor: handle=" + handle + " name=" + pb_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "public_com",
                          "value": handle, "real_name": pb_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="finance_crypto_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
