"""Crypto and blockchain identity platform arms.

Covers ENS, Lens Protocol, Farcaster, Mirror.xyz, and on-chain social profiles.
All passive — public APIs and profile pages only.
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
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def mirror_xyz_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Mirror.xyz web3 writing platform profile."""
        h = _h(seed)
        url = f"https://mirror.xyz/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " — Mirror", " | Mirror")
        if not title or title.lower() in ("mirror", "mirror.xyz", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mirror_xyz_intel",
            title=f"Mirror.xyz: {h}",
            url=url,
            snippet=f"Mirror.xyz web3 writer: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mirror_xyz", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def farcaster_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Farcaster decentralized social network profile (Warpcast API)."""
        h = _h(seed)
        r = await client.get(
            f"https://api.warpcast.com/v2/user-by-username?username={h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        result = d.get("result") or {}
        user = result.get("user") or {}
        if not user:
            return ModuleResult()
        display = user.get("displayName") or user.get("username") or h
        username = user.get("username") or h
        bio = (user.get("profile") or {}).get("bio", {}).get("text", "")[:100]
        followers = user.get("followerCount", 0)
        url = f"https://warpcast.com/{username}"
        snippet = f"Farcaster: {display}"
        if followers:
            snippet += f" ({followers} followers)"
        if bio:
            snippet += f" — {bio}"
        return ModuleResult(findings=[Finding(
            kind="account", source="farcaster_deep_intel",
            title=f"Farcaster: @{username}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "farcaster", "value": username,
                  "url": url, "display_name": display,
                  "real_name": display if " " in display else ""},
        )])
    except Exception:
        return ModuleResult()

async def lens_protocol_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Lens Protocol decentralized social graph profile."""
        h = _h(seed)
        # Lens handles end with .lens
        handle = h if h.endswith(".lens") else f"{h}.lens"
        url = f"https://hey.xyz/u/{h.rstrip('.lens')}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Hey", " - Hey")
        if not title or title.lower() in ("hey", "lens", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="lens_protocol_intel",
            title=f"Lens: {handle}",
            url=url,
            snippet=f"Lens Protocol social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "lens", "value": handle,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def etherscan_profile_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Etherscan.io ENS name or address profile lookup."""
        h = _h(seed)
        # Only try if looks like an ENS name (.eth) or ETH address
        if not (h.endswith(".eth") or re.match(r"^0x[0-9a-f]{40}$", h, re.I)):
            return ModuleResult(skipped="etherscan_profile_intel: not an ENS or ETH address")
        url = f"https://etherscan.io/address/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Etherscan", " - Etherscan")
        if not title or title.lower() in ("etherscan", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="etherscan_profile_intel",
            title=f"Etherscan: {h}",
            url=url,
            snippet=f"Ethereum on-chain identity: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "etherscan", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def coingecko_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """CoinGecko crypto tracker profile search."""
        h = _h(seed)
        r = await client.get(
            f"https://www.coingecko.com/en/search_v2?query={h}",
            headers={"Accept": "application/json"}
        )
        if r.status_code != 200:
            return ModuleResult()
        d = r.json() or {}
        # Look for exact exchange/person match in results
        nfts = d.get("nfts", [])
        for item in nfts[:3]:
            if str(item.get("id", "")).lower() == h.lower() or \
               str(item.get("name", "")).lower().replace(" ", "") == h.lower():
                url = f"https://www.coingecko.com/en/nft/{item.get('id', h)}"
                name = item.get("name") or h
                return ModuleResult(findings=[Finding(
                    kind="account", source="coingecko_intel",
                    title=f"CoinGecko NFT: {name}",
                    url=url,
                    snippet=f"CoinGecko NFT/crypto identity: {name}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "coingecko", "value": h,
                          "url": url, "display_name": name},
                )])
        return ModuleResult()
    except Exception:
        return ModuleResult()

async def opensea_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """OpenSea NFT marketplace profile."""
        h = _h(seed)
        url = f"https://opensea.io/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | OpenSea", " - OpenSea")
        if not title or title.lower() in ("opensea", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="opensea_deep_intel",
            title=f"OpenSea: {h}",
            url=url,
            snippet=f"OpenSea NFT marketplace profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "opensea", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def gitcoin_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Gitcoin Web3 open source grants profile."""
        h = _h(seed)
        url = f"https://gitcoin.co/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Gitcoin", " - Gitcoin")
        if not title or title.lower() in ("gitcoin", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gitcoin_intel",
            title=f"Gitcoin: {h}",
            url=url,
            snippet=f"Gitcoin Web3 open source profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gitcoin", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

