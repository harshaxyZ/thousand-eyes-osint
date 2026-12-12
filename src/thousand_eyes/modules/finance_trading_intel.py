"""Finance, trading, and investment platform intelligence.

Traders and investors often build public identities for social trading.

Sources:
  1. eToro (keyless! — already in regional_social_intel.py) — SKIP

  2. TradingView (keyless!):
     GET https://www.tradingview.com/u/{handle}/
     og:title: "{handle} — TradingView" (not real name usually)
     But: published ideas reveal analysis style + market interests

     TradingView API (keyless!):
     GET https://pine-facade.tradingview.com/pine-facade/translate/{script_id}

     TradingView profile (keyless!):
     Actual profile data via their semi-public API

  3. Robinhood (no public profiles) — SKIP

  4. Coinbase (no public profiles) — SKIP

  5. Coingecko (keyless!):
     GET https://www.coingecko.com/en/coins/{token}
     Token info, not person-based

  6. StockTwits (keyless!):
     GET https://api.stocktwits.com/api/2/users/show.json?username={handle}
     Returns: { user: { username, name, description, followers, following, location } }
     Real name + location keyless!

  7. Seeking Alpha (keyless!):
     GET https://seekingalpha.com/author/{handle}
     og:title: "{Full Name} - Seeking Alpha Author" ← REAL NAME!
     Shows: articles, sector focus

  8. Motley Fool (keyless!):
     GET https://www.fool.com/author/{handle}/
     og:title: "{Full Name} - The Motley Fool" ← REAL NAME!

  9. Zacks (keyless!):
     GET https://www.zacks.com/contributor/{handle}
     Author profiles

  10. InvestorHub (keyless!):
       GET https://investorhub.com/user/{handle}

  11. Quantopian (shutdown) — SKIP

  12. Quantconnect (keyless!):
       GET https://www.quantconnect.com/u/{handle}
       Algorithmic trading platform

  13. Numerai (keyless!):
       GET https://numer.ai/u/{handle}
       AI-driven hedge fund — tournament participants

  14. Fundrise / Cadre (requires auth) — SKIP

  15. StreetEYE (keyless!):
       Financial influencer tracker

STRATEGY: StockTwits API (real name + location! keyless!), Seeking Alpha (real name!), Motley Fool (real name!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def finance_trading_intel(client: Client, seed: str) -> ModuleResult:
    """Finance intel: StockTwits API (real name + location! keyless!), Seeking Alpha, Motley Fool."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="finance_trading_intel: no handle")

    findings: list[Finding] = []

    # 1. StockTwits API (keyless! — real name + location!)
    try:
        st_data: Any = await client.get_json(
            "https://api.stocktwits.com/api/2/users/show.json",
            params={"username": handle},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(st_data, dict) and st_data.get("user"):
            user = st_data.get("user") or {}
            st_name = user.get("name") or ""
            st_location = user.get("location") or ""
            st_description = user.get("description") or ""
            st_followers = user.get("followers") or 0
            st_following = user.get("following") or 0

            if st_name and st_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="finance_trading_intel",
                    title="StockTwits: @" + handle + " → " + st_name
                          + (" (" + st_location + ")" if st_location else ""),
                    url="https://stocktwits.com/" + handle,
                    snippet="StockTwits: handle=" + handle
                            + " name=" + st_name
                            + (" loc=" + st_location if st_location else "")
                            + (" desc=" + st_description[:40] if st_description else "")
                            + (" followers=" + str(st_followers) if st_followers else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "stocktwits",
                          "value": handle,
                          "real_name": st_name,
                          "location": st_location},
                ))
    except Exception:
        pass

    # 2. Seeking Alpha author (real name!)
    try:
        sa_resp = await client.get(
            "https://seekingalpha.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sa_resp.status_code == 200:
            html2 = sa_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            sa_name = re.sub(r'\s*[-–]\s*Seeking Alpha.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sa_name and sa_name.lower() != handle.lower() and "seeking" not in sa_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_trading_intel",
                    title="Seeking Alpha: @" + handle + " → " + sa_name,
                    url="https://seekingalpha.com/author/" + handle,
                    snippet="SeekingAlpha: handle=" + handle + " name=" + sa_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "seekingalpha",
                          "value": handle,
                          "real_name": sa_name},
                ))
    except Exception:
        pass

    # 3. Motley Fool author (real name!)
    try:
        mf_resp = await client.get(
            "https://www.fool.com/author/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mf_resp.status_code == 200:
            html3 = mf_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            mf_name = re.sub(r'\s*[-–]\s*The Motley Fool.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if mf_name and mf_name.lower() != handle.lower() and "fool" not in mf_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_trading_intel",
                    title="Motley Fool: @" + handle + " → " + mf_name,
                    url="https://www.fool.com/author/" + handle + "/",
                    snippet="MotleyFool: handle=" + handle + " name=" + mf_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "motleyfool",
                          "value": handle,
                          "real_name": mf_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="finance_trading_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
