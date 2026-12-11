"""Cryptocurrency intelligence — public blockchain address research.

Crypto addresses are pseudonymous but PUBLIC and permanently recorded.
No private data accessed — only public blockchain records.

Sources:
  1. Blockchain address lookup:
     Bitcoin: GET https://blockchain.info/rawaddr/{address}?limit=1
     Returns: balance, tx_count, first/last tx dates

     Ethereum: GET https://api.etherscan.io/api?module=account&action=balance&address={address}&tag=latest
     Requires API key for heavy use, but basic balance is keyless!

     Actually keyless Ethereum:
     GET https://api.ethplorer.io/getAddressInfo/{address}?apiKey=freekey
     Returns: ETH balance, token balances, transaction count!

  2. ENS domain lookup (Ethereum Name Service):
     GET https://api.thegraph.com/subgraphs/name/ensdomains/ens
     GraphQL query for reverse ENS resolution

     Simpler: GET https://api.ensideas.com/ens/resolve/{name}.eth
     Returns: address, name, avatar, description, twitter, github!

  3. Etherscan address info (keyless basic):
     GET https://api.etherscan.io/api?module=account&action=txlist&address={address}&startblock=0&endblock=99999999&page=1&offset=1&sort=asc&apikey=YourApiKey
     Keyless basic requests allowed!

  4. Crypto donations on GitHub:
     Check README/FUNDING.yml for Bitcoin/ETH addresses
     Already doable via GitHub code search

  5. ENS reverse lookup:
     Someone's ENS name (.eth domain) is their chosen identity!
     e.g., "vitalik.eth" → that's their public identity

     GET https://api.ensideas.com/ens/resolve/{handle}.eth
     Returns: avatar, description, twitter, github, website, email!
     This is GOLD for Ethereum users!

  6. IPFS/Arweave profiles:
     Not easily searchable without hash

  7. Gitcoin (keyless!):
     GET https://gitcoin.co/api/v0.1/profile/{handle}
     Returns: earnings, grants, etc.

  8. Gitcoin profile (keyless!):
     GET https://gitcoin.co/{handle}
     og:title: has name and earnings info

STRATEGY: ENS .eth resolve (twitter + github + email!), Gitcoin profile og:, BTC address lookup
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _looks_like_btc_address(s: str) -> bool:
    """Basic Bitcoin address check."""
    # Legacy P2PKH: starts with 1
    # P2SH: starts with 3
    # Bech32: starts with bc1
    return bool(re.match(r'^(1[a-km-zA-HJ-NP-Z1-9]{25,34}|3[a-km-zA-HJ-NP-Z1-9]{25,34}|bc1[ac-hj-np-z02-9]{11,71})$', s))


def _looks_like_eth_address(s: str) -> bool:
    """Basic Ethereum address check."""
    return bool(re.match(r'^0x[0-9a-fA-F]{40}$', s))


async def crypto_intel(client: Client, seed: str) -> ModuleResult:
    """Crypto intel: ENS .eth resolve (twitter + github!), Gitcoin profile, BTC lookup."""
    seed_clean = seed.strip()
    is_eth_address = _looks_like_eth_address(seed_clean)
    is_btc_address = _looks_like_btc_address(seed_clean)
    is_ens = seed_clean.endswith(".eth")
    is_handle = not is_eth_address and not is_btc_address and not is_ens

    if not (is_eth_address or is_btc_address or is_ens or is_handle):
        return ModuleResult(skipped="crypto_intel: not a crypto address/ENS")

    findings: list[Finding] = []

    # 1. ENS .eth resolve — if it's a handle, try handle.eth
    ens_name = seed_clean if is_ens else seed_clean + ".eth"
    if is_ens or is_handle:
        try:
            ens_data = await client.get_json(
                "https://api.ensideas.com/ens/resolve/" + ens_name,
            )
            if isinstance(ens_data, dict) and ens_data.get("address"):
                address = ens_data.get("address") or ""
                name = ens_data.get("name") or ens_name
                avatar = ens_data.get("avatar") or ""
                description = ens_data.get("description") or ""
                twitter = ens_data.get("twitter") or ens_data.get("com.twitter") or ""
                github = ens_data.get("github") or ens_data.get("com.github") or ""
                email = ens_data.get("email") or ""
                website = ens_data.get("url") or ""

                findings.append(Finding(
                    kind="identity", source="crypto_intel",
                    title="ENS: " + name + " → " + address[:10] + "...",
                    url="https://app.ens.domains/name/" + ens_name,
                    snippet="ENS resolve: name=" + name + " address=" + address[:12]
                            + (" twitter=@" + twitter if twitter else "")
                            + (" github=@" + github if github else "")
                            + (" desc=" + description[:30] if description else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity",
                          "value": "ens_name=" + name + " address=" + address,
                          "eth_address": address,
                          "twitter": twitter, "github": github},
                ))

                if twitter:
                    findings.append(Finding(
                        kind="signal", source="crypto_intel",
                        title="ENS Twitter: @" + twitter,
                        url="https://twitter.com/" + twitter,
                        snippet="ENS: com.twitter=" + twitter,
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "twitter", "value": twitter},
                        emit_lead={"kind": "handle", "value": twitter},
                    ))

                if github:
                    findings.append(Finding(
                        kind="signal", source="crypto_intel",
                        title="ENS GitHub: @" + github,
                        url="https://github.com/" + github,
                        snippet="ENS: com.github=" + github,
                        evidence="api_check", tier=2,
                        data={"class": "account", "platform": "github", "value": github},
                        emit_lead={"kind": "handle", "value": github},
                    ))

                if email:
                    findings.append(Finding(
                        kind="identity", source="crypto_intel",
                        title="ENS email: " + email,
                        url="https://app.ens.domains/name/" + ens_name,
                        snippet="ENS: email=" + email,
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))
        except Exception:
            pass

    # 2. Bitcoin address lookup (if it's a BTC address)
    if is_btc_address:
        try:
            btc_data = await client.get_json(
                "https://blockchain.info/rawaddr/" + seed_clean + "?limit=1",
            )
            if isinstance(btc_data, dict):
                balance = btc_data.get("final_balance") or 0
                n_tx = btc_data.get("n_tx") or 0
                # Convert satoshi to BTC
                btc_balance = float(balance) / 100000000 if balance else 0

                findings.append(Finding(
                    kind="signal", source="crypto_intel",
                    title="Bitcoin address: " + seed_clean[:12] + "... [" + str(n_tx) + " txs]",
                    url="https://blockchain.com/explorer/addresses/btc/" + seed_clean,
                    snippet="Bitcoin: address=" + seed_clean[:20] + "... balance=" + str(btc_balance) + " BTC tx_count=" + str(n_tx),
                    evidence="api_check", tier=2,
                    data={"class": "identity",
                          "value": "btc_address=" + seed_clean + " balance_btc=" + str(btc_balance)},
                ))
        except Exception:
            pass

    # 3. Gitcoin profile
    if is_handle:
        try:
            gc_resp = await client.get(
                "https://gitcoin.co/" + seed_clean,
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if gc_resp.status_code == 200:
                html = gc_resp.text
                title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                og_title = title_m.group(1).strip() if title_m else ""

                if og_title and "Gitcoin" in og_title:
                    gitcoin_name = og_title.replace("| Gitcoin", "").replace("Gitcoin", "").strip()
                    if gitcoin_name:
                        findings.append(Finding(
                            kind="signal", source="crypto_intel",
                            title="Gitcoin: " + gitcoin_name,
                            url="https://gitcoin.co/" + seed_clean,
                            snippet="Gitcoin: og_title=" + gitcoin_name,
                            evidence="page_check", tier=2,
                            data={"class": "account", "platform": "gitcoin",
                                  "value": seed_clean},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="crypto_intel: no crypto data for: " + seed_clean)
    return ModuleResult(findings=findings)
