"""Web3 and NFT platform intelligence — ENS, Lens Protocol, Mirror.xyz.

Web3 identity is rich with public blockchain data and social protocols.

Sources:
  1. ENS (Ethereum Name Service — keyless!):
     GET https://api.thegraph.com/subgraphs/name/ensdomains/ens
     GraphQL query to resolve ENS name → address

     But better: ENS metadata API:
     GET https://metadata.ens.domains/mainnet/0x57f1887a8BF19b14fC0dF6Fd9B2acc9Af147eA85/{tokenId}

     ENS profile data:
     GET https://ens.tools/lookup/{name}.eth
     Returns: avatar, description, url, twitter, github, discord

     ENS web API (keyless!):
     GET https://app.ens.domains/{handle}.eth

  2. Lens Protocol (keyless!):
     GET https://api.lens.dev/graphql (GraphQL)
     Query: profile(handle: "{handle}") → { name, bio, picture, followersCount }

     But keyless REST equivalent:
     GET https://lens.xyz/{handle}
     og: metadata!

  3. Mirror.xyz (keyless!):
     GET https://mirror.xyz/{handle}
     og:title: "{Full Name} | Mirror" ← REAL NAME!
     Decentralized blog platform, mostly real names

  4. Foundation.app (NFT — keyless!):
     GET https://foundation.app/@{handle}
     og:title: "{Full Name} - Foundation" ← REAL NAME!
     NFT marketplace with verified social links

  5. Rarible (NFT — keyless!):
     GET https://rarible.com/user/{address}
     og:title: "{username}"

  6. SuperRare (NFT artist — keyless!):
     GET https://superrare.com/{handle}
     og:title: "{Full Name} - SuperRare" ← REAL NAME!
     Curated NFT marketplace

  7. Zora (NFT — keyless!):
     GET https://zora.co/{handle}
     og:title: "{Full Name}" ← REAL NAME!

  8. Galxe (keyless!):
     GET https://galxe.com/{handle}
     Web3 credential/quest platform

  9. DeWork (keyless!):
     GET https://app.dework.xyz/profile/{handle}
     Web3 task + bounty platform

  10. Gitcoin passport (keyless!):
       Passport score for identity verification

STRATEGY: Mirror.xyz (real name!), Foundation.app (real name!), SuperRare (real name!), Zora (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def web3_intel(client: Client, seed: str) -> ModuleResult:
    """Web3 intel: Mirror.xyz (real name!), Foundation.app (real name!), SuperRare + Zora."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="web3_intel: no handle")

    findings: list[Finding] = []

    # 1. Mirror.xyz (decentralized blog — real name!)
    try:
        mirror_resp = await client.get(
            "https://mirror.xyz/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mirror_resp.status_code == 200:
            html = mirror_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            mirror_name = re.sub(r'\s*\|\s*Mirror.*$', '', og_title).strip()

            if mirror_name and mirror_name.lower() != handle.lower() and "mirror" not in mirror_name.lower():
                findings.append(Finding(
                    kind="identity", source="web3_intel",
                    title="Mirror.xyz: @" + handle + " → " + mirror_name,
                    url="https://mirror.xyz/" + handle,
                    snippet="Mirror: handle=" + handle
                            + " name=" + mirror_name
                            + (" desc=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "mirror",
                          "value": handle,
                          "real_name": mirror_name},
                ))
    except Exception:
        pass

    # 2. Foundation.app NFT marketplace (real name!)
    try:
        fnd_resp = await client.get(
            "https://foundation.app/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fnd_resp.status_code == 200:
            html2 = fnd_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            fnd_name = re.sub(r'\s*[-–]\s*Foundation.*$', '', og_title2).strip()

            if fnd_name and fnd_name.lower() != handle.lower() and "foundation" not in fnd_name.lower():
                findings.append(Finding(
                    kind="identity", source="web3_intel",
                    title="Foundation: @" + handle + " → " + fnd_name,
                    url="https://foundation.app/@" + handle,
                    snippet="Foundation: handle=" + handle + " name=" + fnd_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "foundation",
                          "value": handle,
                          "real_name": fnd_name},
                ))
    except Exception:
        pass

    # 3. Zora (NFT — real name!)
    try:
        zora_resp = await client.get(
            "https://zora.co/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if zora_resp.status_code == 200:
            html3 = zora_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            zora_name = re.sub(r'\s*[-–]\s*Zora.*$', '', og_title3).strip()

            if zora_name and zora_name.lower() != handle.lower() and "zora" not in zora_name.lower():
                findings.append(Finding(
                    kind="identity", source="web3_intel",
                    title="Zora: @" + handle + " → " + zora_name,
                    url="https://zora.co/" + handle,
                    snippet="Zora: handle=" + handle + " name=" + zora_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "zora",
                          "value": handle,
                          "real_name": zora_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="web3_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
