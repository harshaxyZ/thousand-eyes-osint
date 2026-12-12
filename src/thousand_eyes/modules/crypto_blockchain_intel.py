"""Crypto/blockchain/DeFi intelligence — wallet addresses and exchange profiles.

Blockchain addresses are pseudonymous but PUBLIC. Only public records accessed.

Sources:
  Etherscan, BscScan, PolygonScan, DeBank, Zerion, OpenSea, NFTGo,
  Magic Eden, Solana RPC, blockchain.info, Coinbase, Binance, Crypto.com,
  Kraken, CoinGecko portfolio — all keyless or empty-key.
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


def _is_eth(s: str) -> bool:
    return bool(re.match(r"^0x[0-9a-fA-F]{40}$", s))


def _is_btc(s: str) -> bool:
    return bool(re.match(
        r"^(1[a-km-zA-HJ-NP-Z1-9]{25,34}|3[a-km-zA-HJ-NP-Z1-9]{25,34}|bc1[ac-hj-np-z02-9]{11,71})$",
        s,
    ))


async def etherscan_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Ethereum address tx activity via Etherscan."""
        h = seed.strip()
        if not _is_eth(h):
            return ModuleResult()
        r = await client.get(
            f"https://api.etherscan.io/api?module=account&action=txlist"
            f"&address={h}&startblock=0&endblock=99999999&page=1&offset=5&sort=desc",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if d.get("status") != "1":
            return ModuleResult()
        txs = d.get("result") or []
        tx_count = len(txs)
        url = f"https://etherscan.io/address/{h}"
        snippet = f"Etherscan: {h[:10]}… — {tx_count} recent txs on Ethereum mainnet"
        return ModuleResult(findings=[Finding(
            kind="account", source="etherscan_intel",
            title=f"Ethereum: {h[:10]}…",
            url=url, snippet=snippet,
            evidence="api_check", tier=2,
            data={"class": "account", "platform": "ethereum", "value": h, "url": url, "tx_count": tx_count},
        )])
    except Exception:
        return ModuleResult()

async def bscscan_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """BNB Chain address activity via BscScan."""
        h = seed.strip()
        if not _is_eth(h):
            return ModuleResult()
        r = await client.get(
            f"https://api.bscscan.com/api?module=account&action=txlist"
            f"&address={h}&startblock=0&endblock=99999999&page=1&offset=5&sort=desc",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if d.get("status") != "1":
            return ModuleResult()
        txs = d.get("result") or []
        tx_count = len(txs)
        url = f"https://bscscan.com/address/{h}"
        snippet = f"BscScan: {h[:10]}… — {tx_count} recent txs on BNB Chain"
        return ModuleResult(findings=[Finding(
            kind="account", source="bscscan_intel",
            title=f"BNB Chain: {h[:10]}…",
            url=url, snippet=snippet,
            evidence="api_check", tier=2,
            data={"class": "account", "platform": "bsc", "value": h, "url": url, "tx_count": tx_count},
        )])
    except Exception:
        return ModuleResult()

async def polygonscan_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Polygon address activity via PolygonScan."""
        h = seed.strip()
        if not _is_eth(h):
            return ModuleResult()
        r = await client.get(
            f"https://api.polygonscan.com/api?module=account&action=txlist"
            f"&address={h}&startblock=0&endblock=99999999&page=1&offset=5&sort=desc",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        if d.get("status") != "1":
            return ModuleResult()
        txs = d.get("result") or []
        tx_count = len(txs)
        url = f"https://polygonscan.com/address/{h}"
        snippet = f"PolygonScan: {h[:10]}… — {tx_count} recent txs on Polygon"
        return ModuleResult(findings=[Finding(
            kind="account", source="polygonscan_intel",
            title=f"Polygon: {h[:10]}…",
            url=url, snippet=snippet,
            evidence="api_check", tier=2,
            data={"class": "account", "platform": "polygon", "value": h, "url": url, "tx_count": tx_count},
        )])
    except Exception:
        return ModuleResult()

async def debank_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """DeBank DeFi total portfolio balance."""
        h = seed.strip()
        if not _is_eth(h):
            return ModuleResult()
        r = await client.get(
            f"https://pro-openapi.debank.com/v1/user/total_balance?id={h}",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        total = d.get("total_usd_value") or 0
        url = f"https://debank.com/profile/{h}"
        snippet = f"DeBank DeFi: {h[:10]}… — portfolio ${total:,.2f} USD"
        return ModuleResult(findings=[Finding(
            kind="account", source="debank_intel",
            title=f"DeBank: {h[:10]}…",
            url=url, snippet=snippet,
            evidence="api_check", tier=2,
            data={"class": "account", "platform": "debank", "value": h, "url": url, "total_usd": total},
        )])
    except Exception:
        return ModuleResult()

async def zerion_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Zerion wallet portfolio."""
        h = seed.strip()
        if not _is_eth(h):
            return ModuleResult()
        r = await client.get(
            f"https://api.zerion.io/v1/wallets/{h}/portfolio/?currency=usd",
            headers={**_UA, "Accept": "application/json", "Authorization": "Bearer"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        attrs = (d.get("data") or {}).get("attributes") or {}
        total = attrs.get("total") or {}
        total_usd = total.get("positions") or 0
        url = f"https://app.zerion.io/{h}/overview"
        snippet = f"Zerion: {h[:10]}… — ${total_usd:,.2f} portfolio"
        return ModuleResult(findings=[Finding(
            kind="account", source="zerion_intel",
            title=f"Zerion: {h[:10]}…",
            url=url, snippet=snippet,
            evidence="api_check", tier=2,
            data={"class": "account", "platform": "zerion", "value": h, "url": url, "total_usd": total_usd},
        )])
    except Exception:
        return ModuleResult()

async def opensea_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """OpenSea NFT profile with real username, bio, twitter, instagram."""
        h = _h(seed)
        r = await client.get(
            f"https://api.opensea.io/api/v2/accounts/{h}",
            headers={"Accept": "application/json", "x-api-key": ""},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        username = d.get("username") or h
        bio = d.get("bio") or ""
        website = d.get("website") or ""
        twitter = d.get("twitter_username") or ""
        instagram = d.get("instagram_username") or ""
        url = f"https://opensea.io/{h}"
        snippet = f"OpenSea: @{username}"
        if bio:
            snippet += f" — {bio[:60]}"
        socials = [s for s in [
            f"Twitter: @{twitter}" if twitter else "",
            f"Instagram: @{instagram}" if instagram else "",
        ] if s]
        if socials:
            snippet += f" / {', '.join(socials)}"
        return ModuleResult(findings=[Finding(
            kind="account", source="opensea_intel",
            title=f"OpenSea: {username}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={
                "class": "account", "platform": "opensea", "value": h,
                "url": url, "display_name": username, "twitter": twitter,
                "instagram": instagram, "website": website,
            },
        )])
    except Exception:
        return ModuleResult()

async def nftgo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """NFTGo NFT count and metrics."""
        h = seed.strip()
        if not _is_eth(h):
            return ModuleResult()
        r = await client.get(
            f"https://data-api.nftgo.io/eth/v1/address/metrics?address={h}",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        nft_count = d.get("holding_num") or d.get("nft_count") or 0
        url = f"https://nftgo.io/whale-tracking/address/{h}"
        snippet = f"NFTGo: {h[:10]}… — {nft_count} NFTs held"
        return ModuleResult(findings=[Finding(
            kind="account", source="nftgo_intel",
            title=f"NFTGo: {h[:10]}…",
            url=url, snippet=snippet,
            evidence="api_check", tier=2,
            data={"class": "account", "platform": "nftgo", "value": h, "url": url, "nft_count": nft_count},
        )])
    except Exception:
        return ModuleResult()

async def magic_eden_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Magic Eden Solana wallet activities."""
        h = _h(seed)
        r = await client.get(
            f"https://api-mainnet.magiceden.dev/v2/wallets/{h}/activities?offset=0&limit=5",
            headers={**_UA, "Accept": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or []
        tx_count = len(d) if isinstance(d, list) else 0
        if tx_count == 0:
            return ModuleResult()
        url = f"https://magiceden.io/u/{h}"
        snippet = f"Magic Eden (Solana): {h[:12]}… — {tx_count} recent activities"
        return ModuleResult(findings=[Finding(
            kind="account", source="magic_eden_intel",
            title=f"Magic Eden: {h[:12]}…",
            url=url, snippet=snippet,
            evidence="api_check", tier=2,
            data={"class": "account", "platform": "magic_eden", "value": h, "url": url, "tx_count": tx_count},
        )])
    except Exception:
        return ModuleResult()

async def solana_explorer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Solana wallet balance via mainnet-beta RPC."""
        h = _h(seed)
        # Solana addresses are base58, 32-44 chars
        if not re.match(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$", h):
            return ModuleResult()
        r = await client.get(
            "https://api.mainnet-beta.solana.com",
            json_body={"jsonrpc": "2.0", "id": 1, "method": "getBalance", "params": [h]},
            method="POST",
            headers={**_UA, "Content-Type": "application/json"},
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        lamports = (d.get("result") or {}).get("value") or 0
        sol = lamports / 1_000_000_000
        if lamports == 0:
            return ModuleResult()
        url = f"https://explorer.solana.com/address/{h}"
        snippet = f"Solana: {h[:12]}… — {sol:.4f} SOL balance"
        return ModuleResult(findings=[Finding(
            kind="account", source="solana_explorer_intel",
            title=f"Solana: {h[:12]}…",
            url=url, snippet=snippet,
            evidence="api_check", tier=2,
            data={"class": "account", "platform": "solana", "value": h, "url": url, "sol": sol},
        )])
    except Exception:
        return ModuleResult()

async def bitcoin_explorer_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Bitcoin address lookup via blockchain.info."""
        h = seed.strip()
        if not _is_btc(h):
            return ModuleResult()
        r = await client.get(
            f"https://blockchain.info/rawaddr/{h}?limit=1",
            headers=_UA,
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        tx_count = d.get("n_tx") or 0
        balance_satoshi = d.get("final_balance") or 0
        balance_btc = balance_satoshi / 1e8
        url = f"https://www.blockchain.com/btc/address/{h}"
        snippet = f"Bitcoin: {h[:12]}… — {tx_count} txs, {balance_btc:.8f} BTC balance"
        return ModuleResult(findings=[Finding(
            kind="account", source="bitcoin_explorer_intel",
            title=f"Bitcoin: {h[:12]}…",
            url=url, snippet=snippet,
            evidence="api_check", tier=2,
            data={"class": "account", "platform": "bitcoin", "value": h, "url": url,
                  "tx_count": tx_count, "balance_btc": balance_btc},
        )])
    except Exception:
        return ModuleResult()

async def coinbase_profile_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Coinbase public profile og:title detection."""
        h = _h(seed)
        r = await client.get(f"https://www.coinbase.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Coinbase", "| Coinbase")
        if not title or h.lower() in title.lower() and len(title) < len(h) + 5:
            return ModuleResult()
        url = f"https://www.coinbase.com/{h}"
        snippet = f"Coinbase: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="coinbase_profile_intel",
            title=f"Coinbase: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "coinbase", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def binance_profile_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Binance ID profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.binance.com/en/profile/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Binance", "| Binance")
        if not title:
            return ModuleResult()
        url = f"https://www.binance.com/en/profile/{h}"
        snippet = f"Binance: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="binance_profile_intel",
            title=f"Binance: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "binance", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def crypto_com_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Crypto.com profile detection."""
        h = _h(seed)
        r = await client.get(f"https://crypto.com/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Crypto.com", "| Crypto.com")
        if not title:
            return ModuleResult()
        url = f"https://crypto.com/{h}"
        snippet = f"Crypto.com: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="crypto_com_intel",
            title=f"Crypto.com: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "crypto_com", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def kraken_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Kraken profile detection."""
        h = _h(seed)
        r = await client.get(f"https://www.kraken.com/u/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | Kraken", "| Kraken")
        if not title:
            return ModuleResult()
        url = f"https://www.kraken.com/u/{h}"
        snippet = f"Kraken: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="kraken_intel",
            title=f"Kraken: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kraken", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

async def coingecko_portfolio_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """CoinGecko portfolio page detection."""
        h = _h(seed)
        r = await client.get(f"https://www.coingecko.com/en/portfolios/{h}", headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        title = _strip(title, " | CoinGecko", "| CoinGecko")
        if not title:
            return ModuleResult()
        url = f"https://www.coingecko.com/en/portfolios/{h}"
        snippet = f"CoinGecko portfolio: {title}"
        return ModuleResult(findings=[Finding(
            kind="account", source="coingecko_portfolio_intel",
            title=f"CoinGecko: {title}",
            url=url, snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "coingecko", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

