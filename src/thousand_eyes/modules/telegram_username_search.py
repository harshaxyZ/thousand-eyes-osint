"""Telegram username search and cross-platform correlation.

Telegram @usernames are unique identifiers. When a Telegram user
has the same handle on other platforms, we can:
  1. Fragment.com (Telegram username marketplace) — reveals if handle
     was auctioned (shows TON wallet address → blockchain identity!)
  2. Telegram directory sites (tg.guru, lyzem, telemetr.io) for aggregated stats
  3. username.tools multi-platform search for Telegram handles
  4. TGStat username history — usernames that were previously owned

Fragment.com is a goldmine:
  - Public Telegram username auctions use TON blockchain
  - Fragment.com shows the WINNING WALLET ADDRESS for sold usernames
  - TON wallet → can be correlated to other crypto wallets via chain analysis
  - Sale price in TON (popularity metric)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def telegram_username_search(client: Client, seed: str) -> ModuleResult:
    """Telegram username deeper OSINT via Fragment, TGStat, Lyzem."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="telegram_username_search: no handle")

    findings: list[Finding] = []

    # 1. Fragment.com — Telegram username marketplace
    try:
        frag_resp = await client.get(
            "https://fragment.com/username/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if frag_resp.status_code == 200:
            html = frag_resp.text
            # Check if username has sold on Fragment
            sold_m = re.search(r'sold\s+for\s+([\d,.]+)\s+TON', html, re.IGNORECASE)
            price_m = re.search(r'([\d,.]+)\s+TON', html)
            owner_wallet_m = re.search(r'UQ[A-Za-z0-9_-]{46}', html)  # TON mainnet wallet
            status_m = re.search(r'"status"\s*:\s*"([^"]{2,20})"', html)
            is_available = "Available" in html or "not found" in html.lower()
            is_sold = bool(sold_m) or ("Sold" in html and price_m)
            is_on_sale = "On sale" in html

            if owner_wallet_m:
                wallet = owner_wallet_m.group(0)
                findings.append(Finding(
                    kind="signal", source="telegram_username_search",
                    title="Fragment.com TON wallet for @" + handle + ": " + wallet[:20] + "...",
                    url="https://tonscan.org/address/" + wallet,
                    snippet="Fragment.com winner wallet: " + wallet,
                    evidence="profile_page", tier=1,
                    data={"class": "metric", "value": "TON_wallet=" + wallet,
                          "field": "crypto"},
                ))

            if is_sold and price_m:
                price = price_m.group(1)
                findings.append(Finding(
                    kind="signal", source="telegram_username_search",
                    title="Fragment.com: @" + handle + " sold for " + price + " TON",
                    url="https://fragment.com/username/" + handle,
                    snippet="Username @" + handle + " sold on Fragment.com for " + price + " TON",
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "sold=" + price + " TON",
                          "field": "history"},
                ))
            elif is_on_sale:
                findings.append(Finding(
                    kind="signal", source="telegram_username_search",
                    title="Fragment.com: @" + handle + " currently for sale",
                    url="https://fragment.com/username/" + handle,
                    snippet="Username @" + handle + " is listed for sale on Fragment.com",
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "for_sale", "field": "history"},
                ))
    except Exception:
        pass

    # 2. TGStat — Telegram analytics
    try:
        tgstat_resp = await client.get(
            "https://tgstat.com/channel/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if tgstat_resp.status_code == 200:
            html = tgstat_resp.text
            cat_m = re.search(r'category[^>]*>\s*([^<]{3,40})\s*<', html)
            subs_m = re.search(r'subscribers[^>]*>\s*([\d,K]+)\s*<', html, re.IGNORECASE)
            lang_m = re.search(r'"language"\s*:\s*"([^"]{2,20})"', html)

            if cat_m or subs_m:
                cat = cat_m.group(1).strip() if cat_m else ""
                subs = subs_m.group(1).strip() if subs_m else ""
                findings.append(Finding(
                    kind="signal", source="telegram_username_search",
                    title="TGStat: @" + handle + (" " + subs + " subs" if subs else "")
                          + (" [" + cat + "]" if cat else ""),
                    url="https://tgstat.com/channel/@" + handle,
                    snippet="TGStat: subs=" + subs + " category=" + cat + " lang=" + (lang_m.group(1) if lang_m else ""),
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": subs + " Telegram subs",
                          "field": "influence"},
                ))
    except Exception:
        pass

    # 3. t.me/@handle full scrape for description links
    try:
        tme_resp = await client.get(
            "https://t.me/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if tme_resp.status_code == 200:
            html = tme_resp.text
            desc_m = re.search(r'tgme_page_description[^>]*>([^<]{5,300})', html)
            if desc_m:
                desc = desc_m.group(1).strip()
                # Extract external links
                links = re.findall(r'https?://[^\s<>"]{5,100}', desc)
                for link in links[:2]:
                    if "t.me" not in link and "telegram" not in link.lower():
                        findings.append(Finding(
                            kind="signal", source="telegram_username_search",
                            title="Telegram bio link: " + link[:60],
                            url=link,
                            snippet="Link in Telegram description: " + link,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": link},
                        ))
                # At-handle mentions
                at_handles = re.findall(r'@([A-Za-z0-9_]{3,32})', desc)
                for at in at_handles[:2]:
                    if at.lower() != handle.lower():
                        findings.append(Finding(
                            kind="signal", source="telegram_username_search",
                            title="Telegram linked handle: @" + at,
                            url="https://t.me/" + at,
                            snippet="Telegram description mentions @" + at,
                            evidence="profile_page", tier=2,
                            data={"class": "account", "platform": "telegram",
                                  "value": at},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="telegram_username_search: no data for @" + handle)
    return ModuleResult(findings=findings)
