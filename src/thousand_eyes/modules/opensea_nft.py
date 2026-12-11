"""OpenSea NFT + Web3 social OSINT — digital asset identity layer.

NFT ownership + Web3 social platforms reveal identity because:
  1. OpenSea public profile (keyless scrape):
     - Username, bio, website, Twitter, Instagram in profile
     - https://opensea.io/{handle}
     - OpenSea also exposes Ethereum address → Etherscan pivot
  2. Zora: Web3 content platform, art + writing
     - https://zora.co/{handle} → collector name, bio, Twitter
  3. Mirror.xyz: Web3 blog platform
     - Public API: https://mirror.xyz/{address}/api/entries.json
     - For handle: https://mirror.xyz/{handle} scrape → ENS or address
  4. Foundation.app: NFT marketplace
     - https://foundation.app/@{handle} → real name, bio
  5. SuperRare: Digital art platform
     - https://superrare.com/{handle} → bio, social links

Web3 social is an underused OSINT vector because:
  - Wallet addresses are pseudonymous but linkable to ENS
  - NFT bids/purchases are on-chain and public
  - Many Web3 users link Twitter/Instagram to their profiles for social proof
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def opensea_nft(client: Client, seed: str) -> ModuleResult:
    """OpenSea + Zora + Foundation Web3 identity OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="opensea_nft: no handle")

    findings: list[Finding] = []

    # 1. OpenSea public profile scrape
    try:
        os_resp = await client.get(
            "https://opensea.io/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if os_resp.status_code == 200:
            html = os_resp.text
            # OpenSea stores profile data in __NEXT_DATA__ or og tags
            os_title_m = re.search(r'<title>([^<]{3,80})</title>', html)
            os_desc_m = re.search(r'<meta name="description" content="([^"]{5,300})"', html)
            os_twitter_m = re.search(r'"twitter_username"\s*:\s*"([^"]{2,60})"', html)
            os_insta_m = re.search(r'"instagram_username"\s*:\s*"([^"]{2,60})"', html)
            os_website_m = re.search(r'"website_url"\s*:\s*"([^"]{5,200})"', html)
            os_name_m = re.search(r'"display_name"\s*:\s*"([^"]{2,80})"', html)
            os_addr_m = re.search(r'"address"\s*:\s*"(0x[a-fA-F0-9]{40})"', html)
            os_bio_m = re.search(r'"bio"\s*:\s*"([^"]{5,300})"', html)

            os_name = ""
            if os_name_m:
                os_name = os_name_m.group(1)
            elif os_title_m:
                raw = os_title_m.group(1).strip()
                os_name = raw.replace(" | OpenSea", "").replace(" - OpenSea", "").strip()

            if os_name and len(os_name) > 1:
                findings.append(Finding(
                    kind="account", source="opensea_nft",
                    title="OpenSea: " + os_name,
                    url="https://opensea.io/" + handle,
                    snippet="OpenSea display_name=" + os_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "opensea"},
                ))
                if os_name.lower() not in (handle.lower(),
                                           handle.lower().replace("-", " ")):
                    findings.append(Finding(
                        kind="identity", source="opensea_nft",
                        title="OpenSea name: " + os_name,
                        url="https://opensea.io/" + handle,
                        snippet="OpenSea display_name=" + os_name,
                        evidence="profile_page", tier=2,
                        data={"class": "name", "value": os_name},
                    ))

            if os_addr_m:
                addr = os_addr_m.group(1).lower()
                findings.append(Finding(
                    kind="signal", source="opensea_nft",
                    title="OpenSea ETH address: " + addr[:10] + "...",
                    url="https://etherscan.io/address/" + addr,
                    snippet="OpenSea Ethereum address=" + addr,
                    evidence="profile_page", tier=1,
                    data={"class": "identity", "value": addr},
                ))

            for platform, val in [
                ("Twitter", os_twitter_m), ("Instagram", os_insta_m)
            ]:
                if val:
                    p_handle = val.group(1).lstrip("@")
                    findings.append(Finding(
                        kind="signal", source="opensea_nft",
                        title="OpenSea → " + platform + ": @" + p_handle,
                        url=("https://twitter.com/" if platform == "Twitter"
                             else "https://instagram.com/") + p_handle,
                        snippet="OpenSea explicit " + platform + ": " + val.group(1),
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": platform.lower(),
                              "value": p_handle},
                    ))

            if os_website_m:
                website = os_website_m.group(1)
                findings.append(Finding(
                    kind="signal", source="opensea_nft",
                    title="OpenSea website: " + website[:60],
                    url=website,
                    snippet="OpenSea website_url=" + website,
                    evidence="profile_page", tier=1,
                    data={"class": "webmention", "value": website},
                ))
    except Exception:
        pass

    # 2. Foundation.app profile
    try:
        fnd_resp = await client.get(
            "https://foundation.app/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if fnd_resp.status_code == 200:
            html = fnd_resp.text
            fnd_name_m = re.search(r'"name"\s*:\s*"([^"]{2,80})"', html)
            fnd_bio_m = re.search(r'"bio"\s*:\s*"([^"]{5,200})"', html)
            fnd_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            fnd_twitter_m = re.search(r'"twitterUsername"\s*:\s*"([^"]{2,60})"', html)

            fnd_name = ""
            if fnd_name_m:
                fnd_name = fnd_name_m.group(1)
            elif fnd_title_m:
                fnd_name = fnd_title_m.group(1).replace(" on Foundation", "").strip()

            if fnd_name and len(fnd_name) > 1:
                findings.append(Finding(
                    kind="account", source="opensea_nft",
                    title="Foundation.app: " + fnd_name,
                    url="https://foundation.app/@" + handle,
                    snippet="Foundation name=" + fnd_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "foundation"},
                ))
            if fnd_twitter_m:
                tw_h = fnd_twitter_m.group(1).lstrip("@")
                findings.append(Finding(
                    kind="signal", source="opensea_nft",
                    title="Foundation → Twitter: @" + tw_h,
                    url="https://twitter.com/" + tw_h,
                    snippet="Foundation explicit Twitter=" + tw_h,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "twitter", "value": tw_h},
                ))
    except Exception:
        pass

    # 3. Zora profile
    try:
        zora_resp = await client.get(
            "https://zora.co/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if zora_resp.status_code == 200:
            html = zora_resp.text
            zora_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            zora_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
            if zora_title_m:
                zora_name = zora_title_m.group(1).replace(" on Zora", "").strip()
                if zora_name and len(zora_name) > 1:
                    findings.append(Finding(
                        kind="account", source="opensea_nft",
                        title="Zora: " + zora_name,
                        url="https://zora.co/@" + handle,
                        snippet="Zora display_name=" + zora_name,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "zora"},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="opensea_nft: not found on OpenSea, Foundation, or Zora for: " + handle)
    return ModuleResult(findings=findings)
