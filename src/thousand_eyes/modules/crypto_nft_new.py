"""Crypto and NFT platform arms — Etherscan ENS lookup, OpenSea, Rarible."""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_OG_TITLE = re.compile(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', re.I)
_OG_TITLE2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', re.I)


def _og(text: str) -> str:
    m = _OG_TITLE.search(text) or _OG_TITLE2.search(text)
    return m.group(1).strip() if m else ""


async def etherscan_ens(client: Client, seed: str) -> ModuleResult:
    """Etherscan ENS domain lookup — checks if a .eth name exists."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="etherscan_ens: no handle")

    # Accept both "name" and "name.eth"
    ens_name = handle if handle.endswith(".eth") else f"{handle}.eth"
    url = f"https://etherscan.io/enslookup-search?search={ens_name}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        # Look for ENS-related content
        if ens_name.lower() not in r.text.lower() and handle.lower() not in r.text.lower():
            return ModuleResult()
        # Check for "not found" or "no results"
        if "no results" in r.text.lower() or "nothing found" in r.text.lower():
            return ModuleResult()
        title = _og(r.text)
        display = title if title else ens_name
        for suffix in [" | Etherscan", " - Etherscan"]:
            if display.endswith(suffix):
                display = display[: -len(suffix)].strip()
        profile_url = f"https://app.ens.domains/name/{ens_name}"
        return ModuleResult(findings=[Finding(
            kind="account", source="etherscan_ens",
            title=f"ENS domain: {ens_name}",
            url=profile_url,
            snippet=f"Ethereum Name Service (ENS) domain: {ens_name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "etherscan_ens",
                  "value": ens_name, "url": profile_url, "display_name": ens_name},
        )])
    except Exception:
        return ModuleResult()


async def opensea(client: Client, seed: str) -> ModuleResult:
    """OpenSea NFT profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="opensea: no handle")

    url = f"https://opensea.io/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "opensea" == title.lower():
            return ModuleResult()
        for suffix in [" | OpenSea", " - OpenSea"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="opensea",
            title=f"OpenSea: {handle}",
            url=url,
            snippet=f"OpenSea NFT profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "opensea",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


async def rarible(client: Client, seed: str) -> ModuleResult:
    """Rarible NFT marketplace profile — og:title check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="rarible: no handle")

    url = f"https://rarible.com/user/{handle}"
    try:
        r = await client.get(url)
        if r.status_code != 200:
            return ModuleResult()
        title = _og(r.text)
        if not title or "not found" in title.lower() or "rarible" == title.lower():
            return ModuleResult()
        for suffix in [" | Rarible", " - Rarible"]:
            if title.endswith(suffix):
                title = title[: -len(suffix)].strip()
        if not title:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="rarible",
            title=f"Rarible: {handle}",
            url=url,
            snippet=f"Rarible NFT marketplace profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "rarible",
                  "value": handle, "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
