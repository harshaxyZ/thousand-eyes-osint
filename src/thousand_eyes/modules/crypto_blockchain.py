"""Crypto and blockchain platform arm — OpenSea, Rarible, Foundation, Zora, Lens/Hey,
Farcaster/Warpcast, CoinMarketCap, Etherscan ENS.

Web3 social profiles often link to real-world identities through ENS records,
Twitter/GitHub links, and display names.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.I)
    return m.group(1).strip() if m else ""


async def opensea_profile(client: Client, seed: str) -> ModuleResult:
    """OpenSea: NFT marketplace — og:title exposes collector/artist display name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="opensea_profile: no handle")

    url = f"https://opensea.io/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        # Format: "Name - OpenSea" or "Name | OpenSea"
        for suf in [" - OpenSea", " | OpenSea"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("opensea", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="opensea_profile",
            title=f"OpenSea: {handle}",
            url=url,
            snippet=f"OpenSea NFT marketplace profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "opensea_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def rarible_user(client: Client, seed: str) -> ModuleResult:
    """Rarible: NFT marketplace — og:title exposes artist/collector display name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="rarible_user: no handle")

    url = f"https://rarible.com/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" - Rarible", " | Rarible"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("rarible", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rarible_user",
            title=f"Rarible: {handle}",
            url=url,
            snippet=f"Rarible NFT marketplace profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rarible_user",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def foundation_app(client: Client, seed: str) -> ModuleResult:
    """Foundation.app: NFT art platform — og:title exposes artist display name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="foundation_app: no handle")

    url = f"https://foundation.app/@{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Foundation", " - Foundation"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("foundation", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="foundation_app",
            title=f"Foundation.app: {handle}",
            url=url,
            snippet=f"Foundation NFT art platform profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "foundation_app",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def zora_profile(client: Client, seed: str) -> ModuleResult:
    """Zora: NFT creation/collection platform — og:title exposes creator name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="zora_profile: no handle")

    url = f"https://zora.co/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Zora", " - Zora"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("zora", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zora_profile",
            title=f"Zora: {handle}",
            url=url,
            snippet=f"Zora NFT platform profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zora_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def lens_protocol(client: Client, seed: str) -> ModuleResult:
    """Lens Protocol via Hey.xyz: decentralized social — og:title exposes real name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="lens_protocol: no handle")

    url = f"https://hey.xyz/u/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" • Hey", " | Hey", " - Hey"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("hey", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="lens_protocol",
            title=f"Lens Protocol (Hey): {handle}",
            url=url,
            snippet=f"Lens Protocol decentralized social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lens_protocol",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def farcaster_profile(client: Client, seed: str) -> ModuleResult:
    """Farcaster via Warpcast: decentralized social network — og:title exposes name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="farcaster_profile: no handle")

    url = f"https://warpcast.com/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | Warpcast", " - Warpcast"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("warpcast", "farcaster", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="farcaster_profile",
            title=f"Farcaster/Warpcast: {handle}",
            url=url,
            snippet=f"Farcaster decentralized social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "farcaster_profile",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def coinmarketcap_user(client: Client, seed: str) -> ModuleResult:
    """CoinMarketCap: crypto market data — community profile exposes user name."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="coinmarketcap_user: no handle")

    url = f"https://coinmarketcap.com/community/profile/{handle}/"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        for suf in [" | CoinMarketCap", " - CoinMarketCap"]:
            if suf.lower() in title.lower():
                title = title[:title.lower().rfind(suf.lower())].strip()
        if not title or title.lower() in ("coinmarketcap", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="coinmarketcap_user",
            title=f"CoinMarketCap: {handle}",
            url=url,
            snippet=f"CoinMarketCap community profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "coinmarketcap_user",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def etherscan_ens(client: Client, seed: str) -> ModuleResult:
    """Etherscan ENS: check if an ENS name {handle}.eth resolves to an Ethereum address."""
    handle = seed.strip().lstrip("@").lower()
    if not handle:
        return ModuleResult(skipped="etherscan_ens: no handle")

    # Strip .eth suffix if already present
    if handle.endswith(".eth"):
        ens_name = handle
    else:
        ens_name = f"{handle}.eth"

    # Use Etherscan ENS lookup (keyless public endpoint)
    url = f"https://api.etherscan.io/api?module=accounts&action=lookup&domain={ens_name}"
    findings: list[Finding] = []
    try:
        r = await client.get(url, headers={"Accept": "application/json"})
        if r.status_code == 200:
            data = r.json() if hasattr(r, "json") else {}
            status = (data or {}).get("status") or "0"
            result = (data or {}).get("result") or ""
            if status == "1" and result and result.startswith("0x"):
                eth_url = f"https://etherscan.io/enslookup-search?search={ens_name}"
                findings.append(Finding(
                    kind="account", source="etherscan_ens",
                    title=f"ENS: {ens_name}",
                    url=eth_url,
                    snippet=f"ENS domain {ens_name} resolves to {result[:10]}...",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "etherscan_ens",
                          "value": ens_name, "url": eth_url, "eth_address": result},
                ))
    except Exception:
        pass

    # Also check ENS app directly
    if not findings:
        ens_url = f"https://app.ens.domains/{ens_name}"
        try:
            r2 = await client.get(ens_url)
            if r2.status_code == 200 and ens_name in r2.text:
                findings.append(Finding(
                    kind="account", source="etherscan_ens",
                    title=f"ENS: {ens_name}",
                    url=ens_url,
                    snippet=f"Ethereum Name Service domain: {ens_name}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "etherscan_ens",
                          "value": ens_name, "url": ens_url},
                ))
        except Exception:
            pass

    return ModuleResult(findings=findings)
