"""Cryptocurrency deep intelligence — wallet tracking and on-chain identity linking.

Crypto addresses are pseudonymous but often de-anonymized through public data.

IMPORTANT: We only use public blockchain explorers (passive lookup, not probing).
No private data, no KYC lookups.

Sources:
  1. Ethereum Blockchain (keyless! — Etherscan):
     GET https://api.etherscan.io/api?module=account&action=txlist&address={address}&startblock=0&endblock=99999999&sort=desc&apikey=YourApiKeyToken
     keyless tier works with limited access:
     GET https://api.etherscan.io/api?module=account&action=balance&address={address}&tag=latest&apikey=YourApiKeyToken
     (Rate limited without key but public)

     Better for handle → wallet:
     GET https://api.etherscan.io/api?module=account&action=txlist&address=...

  2. ENS domains (keyless! — already in crypto_intel.py):
     Already covered via ENS resolve

  3. Bitcoin blockchain (keyless! — already in crypto_intel.py):
     Already covered via blockchain.info

  4. GitHub → ETH address extraction:
     Users often put ETH addresses in their GitHub README

  5. Gitcoin (keyless! — already in crypto_intel.py):
     Already covered

  6. Zapper.fi (DeFi portfolio — keyless!):
     GET https://api.zapper.fi/v2/apps?addresses[]={address}
     Returns: DeFi app usage (reveals sophisticated user vs basic)

  7. OpenSea (NFT marketplace — keyless!):
     GET https://api.opensea.io/api/v1/account/{address}
     Returns: username, bio, website, twitter!

     GET https://api.opensea.io/api/v2/accounts/{address}
     Returns: profile data

  8. Nansen (requires API key) — SKIP

  9. Dune Analytics (requires login) — SKIP

  10. DeBank (DeFi portfolio — keyless!):
       GET https://api.debank.com/user/addr?addr={address}
       Returns: profile with used_chains, total_usd_value!

  11. Coin listing profile pages:
       Coinbase listing: GET https://www.coinbase.com/en/price/{coin}
       Not useful for person pivot

  12. BitInfoCharts (keyless!):
       GET https://bitinfocharts.com/bitcoin/address/{address}
       og: tags with balance, transactions!

STRATEGY: OpenSea (NFT profile → twitter/website/username!), DeBank (portfolio value = wealth indicator!), ENS reverse lookup
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _is_eth_address(s: str) -> bool:
    """Check if string looks like an ETH address."""
    return bool(re.match(r'^0x[a-fA-F0-9]{40}$', s))


def _is_btc_address(s: str) -> bool:
    """Check if string looks like a Bitcoin address."""
    return bool(re.match(r'^[13][a-km-zA-HJ-NP-Z1-9]{25,34}$|^bc1[a-z0-9]{39,59}$', s))


async def crypto_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Crypto deep intel: OpenSea (twitter + username!), DeBank (portfolio), BitInfoCharts."""
    seed_clean = seed.strip()

    is_eth = _is_eth_address(seed_clean)
    is_btc = _is_btc_address(seed_clean)
    is_ens = seed_clean.endswith(".eth")

    if not (is_eth or is_btc or is_ens):
        return ModuleResult(skipped="crypto_deep_intel: not a crypto address/ENS")

    findings: list[Finding] = []

    # Normalize ETH address
    eth_address = seed_clean if is_eth else ""

    # 1. OpenSea profile (keyless! — links Twitter + website + username!)
    if is_eth or is_ens:
        try:
            opensea_data = await client.get_json(
                "https://api.opensea.io/api/v2/accounts/" + (eth_address or seed_clean),
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(opensea_data, dict) and opensea_data.get("address"):
                os_username = opensea_data.get("username") or ""
                os_bio = opensea_data.get("bio") or ""
                os_website = opensea_data.get("website") or ""
                os_twitter = opensea_data.get("twitter_username") or ""
                os_instagram = opensea_data.get("instagram_username") or ""

                if os_username or os_twitter:
                    findings.append(Finding(
                        kind="identity", source="crypto_deep_intel",
                        title="OpenSea: " + (os_username or seed_clean[:10] + "...")
                              + (" → @" + os_twitter if os_twitter else ""),
                        url="https://opensea.io/" + (os_username or eth_address),
                        snippet="OpenSea: address=" + seed_clean[:10] + "..."
                                + (" username=" + os_username if os_username else "")
                                + (" twitter=@" + os_twitter if os_twitter else "")
                                + (" instagram=@" + os_instagram if os_instagram else "")
                                + (" website=" + os_website[:30] if os_website else "")
                                + (" bio=" + os_bio[:30] if os_bio else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "opensea",
                              "value": seed_clean,
                              "username": os_username,
                              "twitter": os_twitter},
                        emit_lead={"kind": "handle", "value": os_twitter} if os_twitter else None,
                    ))
        except Exception:
            pass

    # 2. DeBank DeFi portfolio (keyless! — portfolio value = wealth indicator!)
    if is_eth:
        try:
            debank_data = await client.get_json(
                "https://api.debank.com/user/addr?addr=" + eth_address,
                headers={"User-Agent": "Mozilla/5.0",
                         "Origin": "https://debank.com"},
            )
            if isinstance(debank_data, dict) and debank_data.get("data"):
                data = debank_data.get("data") or {}
                used_chains = data.get("used_chains") or []
                total_value = data.get("total_usd_value") or 0
                name = data.get("name") or ""
                web3_id = data.get("web3_id") or ""

                if used_chains or total_value:
                    findings.append(Finding(
                        kind="signal", source="crypto_deep_intel",
                        title="DeBank: " + eth_address[:10] + "..."
                              + (" (" + web3_id + ")" if web3_id else "")
                              + (" — $" + str(int(total_value)) + " portfolio" if total_value else ""),
                        url="https://debank.com/profile/" + eth_address,
                        snippet="DeBank: address=" + eth_address[:10] + "..."
                                + (" web3_id=" + web3_id if web3_id else "")
                                + (" total_value=$" + str(int(total_value)) if total_value else "")
                                + (" chains=" + ",".join(used_chains[:4]) if used_chains else ""),
                        evidence="api_check", tier=2,
                        data={"class": "news", "value": "defi_portfolio",
                              "total_value_usd": total_value,
                              "chains": used_chains[:4]},
                    ))
        except Exception:
            pass

    # 3. BitInfoCharts for Bitcoin addresses
    if is_btc:
        try:
            bic_resp = await client.get(
                "https://bitinfocharts.com/bitcoin/address/" + seed_clean,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if bic_resp.status_code == 200:
                html = bic_resp.text
                # Look for balance and transaction count
                balance_m = re.search(r'(\d+\.?\d*)\s*BTC', html[:3000])
                tx_m = re.search(r'(\d+)\s*transactions', html[:3000], re.IGNORECASE)

                balance = balance_m.group(1) if balance_m else ""
                tx_count = tx_m.group(1) if tx_m else ""

                if balance or tx_count:
                    findings.append(Finding(
                        kind="signal", source="crypto_deep_intel",
                        title="Bitcoin: " + seed_clean[:10] + "..."
                              + (" — " + balance + " BTC" if balance else "")
                              + (" (" + tx_count + " txns)" if tx_count else ""),
                        url="https://bitinfocharts.com/bitcoin/address/" + seed_clean,
                        snippet="BitInfoCharts: address=" + seed_clean[:10] + "..."
                                + (" balance=" + balance + "BTC" if balance else "")
                                + (" transactions=" + tx_count if tx_count else ""),
                        evidence="page_check", tier=2,
                        data={"class": "news", "value": "btc_address",
                              "balance_btc": balance},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="crypto_deep_intel: no data for: " + seed_clean[:20] + "...")
    return ModuleResult(findings=findings)
