"""ENS + Etherscan + Unstoppable Domains — Web3 identity OSINT.

The Ethereum Name Service (ENS) is a decentralized identity system:
  - {name}.eth → Ethereum address → wallet history
  - ENS records are publicly readable and often contain:
    * email (self-declared)
    * url (personal website)
    * twitter (handle)
    * github (handle)
    * discord (handle)
    * telegram (handle)
    * description (bio)

ENS resolution via multiple free APIs:
  - ensideas.com: keyless, returns address + all text records
  - Cloudflare DoH for reverse ENS

Etherscan:
  - Address labels (companies: Binance, Coinbase, etc.)
  - Token holdings → NFT ownership
  - Transaction patterns → timezone hints

Unstoppable Domains (UD):
  - .crypto, .nft, .x, .wallet domains
  - Each has owner address + text records (email, twitter, etc.)
  - API: https://api.unstoppabledomains.com/resolve/domains/{domain}.crypto

This is crucial for Web3-active users who may have different handles
in Web3 vs Web2 but link them through ENS records.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def ens_web3(client: Client, seed: str) -> ModuleResult:
    """ENS + Etherscan + Unstoppable Domains Web3 identity OSINT."""
    query = seed.strip().lower()
    if not query:
        return ModuleResult(skipped="ens_web3: no query")

    findings: list[Finding] = []

    # Determine query type
    is_eth_address = bool(re.match(r'^0x[a-f0-9]{40}$', query, re.IGNORECASE))
    is_ens_name = query.endswith(".eth")
    is_ud_domain = any(query.endswith(ext) for ext in
                       [".crypto", ".nft", ".x", ".wallet", ".dao", ".blockchain"])

    # For handle seeds, try as ENS name: {handle}.eth
    if not is_eth_address and not is_ens_name and not is_ud_domain:
        query_as_ens = query + ".eth"
    else:
        query_as_ens = query if is_ens_name else ""

    # 1. ENS name lookup (via ENSideas keyless API)
    for ens_name in [query_as_ens, query] if query_as_ens != query else [query]:
        if not ens_name.endswith(".eth"):
            continue
        try:
            ens_data = await client.get_json(
                "https://ensideas.com/ens/resolve/" + ens_name,
                timeout=5.0,
            )
            if isinstance(ens_data, dict) and ens_data.get("address"):
                address = ens_data.get("address") or ""
                name = ens_data.get("name") or ens_name
                records = ens_data.get("records") or {}
                avatar = ens_data.get("avatar") or ""

                findings.append(Finding(
                    kind="account", source="ens_web3",
                    title="ENS: " + ens_name + " → " + address[:10] + "...",
                    url="https://app.ens.domains/name/" + ens_name,
                    snippet="ENS name=" + ens_name + " address=" + address,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "ens",
                          "value": address},
                ))

                # Extract records
                record_map = {
                    "email": ("identity", "email_keyed", "email"),
                    "url": ("signal", "profile_page", "webmention"),
                    "com.twitter": ("signal", "profile_page", "twitter"),
                    "com.github": ("signal", "profile_page", "github"),
                    "org.telegram": ("signal", "profile_page", "telegram"),
                    "com.discord": ("signal", "profile_page", "discord"),
                    "description": ("identity", "profile_page", "bio"),
                }
                for key, (kind, evidence, ptype) in record_map.items():
                    val = records.get(key) or ""
                    if val:
                        is_email = ptype == "email"
                        findings.append(Finding(
                            kind=kind, source="ens_web3",
                            title="ENS " + key + ": " + val[:60],
                            url="https://app.ens.domains/name/" + ens_name,
                            snippet="ENS record " + key + "=" + val,
                            evidence=evidence, tier=1,
                            data={"class": ptype, "value": val},
                            emit_lead={"kind": "email", "value": val} if is_email else None,
                        ))
                break  # Found
        except Exception:
            pass

    # 2. Etherscan address labels (if we have an address)
    if is_eth_address:
        try:
            eth_resp = await client.get(
                "https://etherscan.io/address/" + query,
                headers={"User-Agent": "Mozilla/5.0"},
                timeout=5.0,
                follow_redirects=True,
            )
            if eth_resp.status_code == 200:
                html = eth_resp.text
                # Look for address labels
                label_m = re.search(r'<span[^>]*class="[^"]*badge[^"]*"[^>]*>([^<]{3,80})</span>', html)
                ens_m = re.search(r'ENS:\s*([a-z0-9-]+\.eth)', html, re.IGNORECASE)
                token_count_m = re.search(r'(\d+)\s+Token[s]?\s+Balance', html)

                if label_m:
                    label = label_m.group(1).strip()
                    findings.append(Finding(
                        kind="signal", source="ens_web3",
                        title="Etherscan label: " + label,
                        url="https://etherscan.io/address/" + query,
                        snippet="Etherscan address label: " + label,
                        evidence="profile_page", tier=1,
                        data={"class": "employer", "value": label},
                    ))
                if ens_m:
                    ens_name = ens_m.group(1)
                    findings.append(Finding(
                        kind="signal", source="ens_web3",
                        title="Etherscan ENS: " + ens_name,
                        url="https://app.ens.domains/name/" + ens_name,
                        snippet="Ethereum address maps to ENS: " + ens_name,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "ens", "value": ens_name},
                    ))
        except Exception:
            pass

    # 3. Unstoppable Domains
    for ud_ext in [".crypto", ".nft", ".x"]:
        ud_name = (query if query.endswith(ud_ext) else query.rstrip(".") + ud_ext)
        try:
            ud_data = await client.get_json(
                "https://api.unstoppabledomains.com/resolve/domains/" + ud_name,
                timeout=4.0,
            )
            if isinstance(ud_data, dict):
                owner = ud_data.get("owner") or ""
                records = ud_data.get("records") or {}
                if owner or records:
                    findings.append(Finding(
                        kind="account", source="ens_web3",
                        title="Unstoppable Domain: " + ud_name,
                        url="https://unstoppabledomains.com/d/" + ud_name,
                        snippet="UD domain=" + ud_name + " owner=" + owner[:20],
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "unstoppable_domains"},
                    ))
                    email_ud = records.get("whois.email.value") or ""
                    if email_ud:
                        findings.append(Finding(
                            kind="identity", source="ens_web3",
                            title="UD email: " + email_ud,
                            url="https://unstoppabledomains.com/d/" + ud_name,
                            snippet="Unstoppable Domains email=" + email_ud,
                            evidence="email_keyed", tier=1,
                            data={"class": "email", "value": email_ud},
                            emit_lead={"kind": "email", "value": email_ud},
                        ))
                    break
        except Exception:
            continue

    if not findings:
        return ModuleResult(error="ens_web3: no Web3 identity for: " + query)
    return ModuleResult(findings=findings)
