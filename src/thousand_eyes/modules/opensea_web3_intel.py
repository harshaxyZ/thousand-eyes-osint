"""OpenSea + Web3 NFT OSINT — profile + account API.

OpenSea profiles often contain real names (financial accountability for NFT sales).
Exposes:
  - Profile page og:title for display name
  - OpenSea Account API v2: ETH address, bio, twitter_username, website_url
  - Collections count

No API key required for public account lookups.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def opensea_web3_intel(client: Client, seed: str) -> ModuleResult:
    """OpenSea profile + API: ETH address, real name, NFT collections."""
    handle = seed.strip().lstrip("@").split("/")[0]
    if not handle:
        return ModuleResult(skipped="opensea_web3_intel: no handle")

    findings: list[Finding] = []
    profile_url = f"https://opensea.io/{handle}"

    # 1. OpenSea profile page — og:title for display name
    try:
        resp = await client.get(
            profile_url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                og_title = m.group(1).strip()
                # Typical format: "Name | OpenSea" or just "Name"
                name = re.sub(r'\s*[|–-]\s*OpenSea.*$', '', og_title, flags=re.IGNORECASE).strip()
                if name and name.lower() not in (handle.lower(), "opensea"):
                    findings.append(Finding(
                        kind="identity", source="opensea_web3_intel",
                        title=f"OpenSea display name: {name}",
                        url=profile_url,
                        snippet=f"OpenSea og:title → {name}",
                        evidence="body_named", tier=1,
                        data={"class": "name", "value": name, "platform": "opensea"},
                    ))

            m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m2:
                desc = m2.group(1).strip()
                if desc and len(desc) > 10:
                    findings.append(Finding(
                        kind="signal", source="opensea_web3_intel",
                        title=f"OpenSea: @{handle}",
                        url=profile_url,
                        snippet=desc[:160],
                        evidence="handle_only", tier=2,
                        data={"class": "account", "platform": "opensea", "value": handle},
                    ))
    except Exception:
        pass

    # 2. OpenSea Account API v2 (keyless for public accounts)
    try:
        api_resp = await client.get(
            f"https://api.opensea.io/api/v2/accounts/{handle}",
            headers={
                "Accept": "application/json",
                "User-Agent": "Mozilla/5.0",
            },
        )
        if api_resp.status_code == 200:
            data = api_resp.json() or {}
            address = (data.get("address") or "").strip()
            bio = (data.get("bio") or "").strip()
            twitter = (data.get("twitter_username") or "").strip()
            website = (data.get("website_url") or "").strip()
            username = (data.get("username") or handle).strip()

            if address and address.startswith("0x"):
                findings.append(Finding(
                    kind="identity", source="opensea_web3_intel",
                    title=f"OpenSea ETH address: {address[:10]}…",
                    url=f"https://etherscan.io/address/{address}",
                    snippet=f"OpenSea → ETH: {address}",
                    evidence="body_named", tier=1,
                    data={"class": "record", "value": address, "field": "eth_address", "platform": "opensea"},
                ))

            if bio:
                findings.append(Finding(
                    kind="signal", source="opensea_web3_intel",
                    title="OpenSea bio",
                    url=profile_url,
                    snippet=bio[:200],
                    evidence="handle_only", tier=2,
                    data={"class": "bio", "value": bio[:300], "platform": "opensea"},
                ))

            if twitter:
                findings.append(Finding(
                    kind="signal", source="opensea_web3_intel",
                    title=f"OpenSea → Twitter: @{twitter}",
                    url=f"https://twitter.com/{twitter}",
                    snippet=f"OpenSea profile links Twitter @{twitter}",
                    evidence="body_named", tier=2,
                    data={"class": "account", "platform": "twitter", "value": twitter},
                ))

            if website and website.startswith("http"):
                findings.append(Finding(
                    kind="signal", source="opensea_web3_intel",
                    title=f"OpenSea website: {website[:60]}",
                    url=website,
                    snippet=f"OpenSea profile website: {website}",
                    evidence="handle_only", tier=2,
                    data={"class": "webmention", "value": website, "platform": "opensea"},
                ))
    except Exception:
        pass

    # 3. Collections by this user
    try:
        col_resp = await client.get(
            f"https://api.opensea.io/api/v2/collections",
            params={"creator_username": handle, "limit": "3"},
            headers={"Accept": "application/json"},
        )
        if col_resp.status_code == 200:
            col_data = col_resp.json() or {}
            collections = col_data.get("collections") or []
            if collections:
                col_names = [c.get("name") or c.get("slug") or "" for c in collections[:3]]
                findings.append(Finding(
                    kind="signal", source="opensea_web3_intel",
                    title=f"OpenSea collections: {len(collections)} found",
                    url=f"https://opensea.io/{handle}/created",
                    snippet="Collections: " + ", ".join(col_names[:3]),
                    evidence="handle_only", tier=2,
                    data={"class": "metric", "value": f"collections={len(collections)}", "platform": "opensea"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"opensea_web3_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
