"""Finance, investing, and personal finance platform intelligence.

Investors expose real identities through financial community platforms.

Sources:
  1. Seeking Alpha (keyless! — real name!):
     GET https://seekingalpha.com/author/{handle}
     og:title: "{Full Name} - Seeking Alpha" ← REAL NAME!
     Shows: articles, followers, real name!
  2. Motley Fool (keyless! — real name!):
     GET https://www.fool.com/author/{handle}
     og:title: "{Full Name} - The Motley Fool" ← REAL NAME!
     Shows: articles, investing advice
  3. Investopedia (keyless! — real name!):
     GET https://www.investopedia.com/contributors/{handle}
     og:title: "{Full Name} - Investopedia" ← REAL NAME!
  4. Zacks Investment Research (keyless!):
     Not profile-based by username
  5. StockTwits (keyless! — real name!):
     GET https://stocktwits.com/{handle}
     og:title: "{Full Name} - StockTwits" ← REAL NAME!
     Shows: stocks followed, followers
  6. Robinhood (keyless!):
     Not profile-based
  7. Personal Capital (keyless!):
     Not profile-based
  8. NerdWallet (keyless! — real name!):
     GET https://www.nerdwallet.com/contributors/{handle}
     og:title: "{Full Name} - NerdWallet" ← REAL NAME!
  9. ValueInvestorsClub (keyless!):
     Not profile-based by username
  10. Betterment (keyless!):
       Not profile-based
  11. Wealthsimple (keyless! — real name!):
       GET https://wealthsimple.com/en/magazine/author/{handle}
       og:title: "{Full Name} - Wealthsimple" ← REAL NAME!
  12. Bankrate (keyless! — real name!):
       GET https://www.bankrate.com/authors/{handle}
       og:title: "{Full Name} - Bankrate" ← REAL NAME!

STRATEGY: Seeking Alpha (real name!), StockTwits (real name!), Motley Fool (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def finance_investing_intel(client: Client, seed: str) -> ModuleResult:
    """Finance intel: Seeking Alpha (real name!), StockTwits (real name!), Motley Fool."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="finance_investing_intel: no handle")

    findings: list[Finding] = []

    # 1. Seeking Alpha (real name + articles!)
    try:
        sa_resp = await client.get(
            "https://seekingalpha.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sa_resp.status_code == 200:
            html = sa_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            sa_name = re.sub(r'\s*[-–]\s*Seeking\s*Alpha.*$', '', og_title, flags=re.IGNORECASE).strip()

            if sa_name and sa_name.lower() != handle.lower() and "seeking" not in sa_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_investing_intel",
                    title="Seeking Alpha: @" + handle + " → " + sa_name,
                    url="https://seekingalpha.com/author/" + handle,
                    snippet="Seeking Alpha: handle=" + handle + " name=" + sa_name + " [investment articles + followers]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "seeking_alpha",
                          "value": handle, "real_name": sa_name},
                ))
    except Exception:
        pass

    # 2. StockTwits (real name + stocks!)
    try:
        st_resp = await client.get(
            "https://stocktwits.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if st_resp.status_code == 200:
            html2 = st_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            st_name = re.sub(r'\s*[-–]\s*StockTwits.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if st_name and st_name.lower() != handle.lower() and "stocktwits" not in st_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_investing_intel",
                    title="StockTwits: @" + handle + " → " + st_name,
                    url="https://stocktwits.com/" + handle,
                    snippet="StockTwits: handle=" + handle + " name=" + st_name + " [stocks followed + followers]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "stocktwits",
                          "value": handle, "real_name": st_name},
                ))
    except Exception:
        pass

    # 3. Motley Fool author (real name!)
    try:
        mf_resp = await client.get(
            "https://www.fool.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mf_resp.status_code == 200:
            html3 = mf_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            mf_name = re.sub(r'\s*[-–]\s*The\s*Motley\s*Fool.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if mf_name and mf_name.lower() != handle.lower() and "fool" not in mf_name.lower():
                findings.append(Finding(
                    kind="identity", source="finance_investing_intel",
                    title="Motley Fool: @" + handle + " → " + mf_name,
                    url="https://www.fool.com/author/" + handle,
                    snippet="Motley Fool: handle=" + handle + " name=" + mf_name + " [investment advice author]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "motley_fool",
                          "value": handle, "real_name": mf_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="finance_investing_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
