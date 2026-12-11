"""Financial/crypto intelligence — public blockchain, crowdfunding, donation links.

PASSIVE financial intelligence (no account access, no transactions):

  1. Ethereum address lookup (keyless!):
     If email/handle → check if associated ETH address visible:

     ENS (Ethereum Name Service):
     GET https://api.thegraph.com/subgraphs/name/ensdomains/ens
     Query for {handle}.eth → owner address

     Also: GET https://api.ens.domains/u/{handle}.eth
     Returns: address, contenthash (IPFS), text records (email, url, twitter!)
     ENS text records ARE FREE to look up and often contain email/twitter!

  2. Bitcoin address lookup:
     Not usually linked to identity unless person shared it

  3. OpenSea NFT profile (already in opensea_nft arm):
     Skip

  4. Gitcoin grants (Ethereum-based crowdfunding for open source):
     GET https://gitcoin.co/api/v0.1/profile/{handle}
     Returns: github_handle, earning_in_period, total_earned, total_funded
     Keyless! Reveals:
     - Is this person a successful open source dev?
     - How much have they raised?
     - What grants have they created?

  5. Coindrop.to:
     GET https://coindrop.to/{handle}
     og:title: "{Name}'s Coindrop"
     Reveals: name + all crypto wallet addresses they accept!

  6. Cointr.ee (like Linktree but for crypto):
     GET https://cointr.ee/{handle}
     Shows all payment methods

  7. Crypto Payments:
     - Bitcoin donation addresses in README files
     - Ethereum addresses in bio text
     - Lightning Network address (user@domain.com format = LNURL)

  8. Patreon (monetary support):
     GET https://www.patreon.com/api/oauth2/v2/user?include=campaign
     Requires auth but HTML:
     GET https://www.patreon.com/{handle}
     og:description reveals "X patrons, $Y/month"

  9. Ko-fi (tip platform):
     Already in payment_intel arm

  10. BuyMeACoffee:
      GET https://www.buymeacoffee.com/{handle}
      og:title: "{Name} - Buy Me a Coffee"
      og:description: "Support me on Buy Me a Coffee! ..."
      Reveals: name!

  11. OpenCollective financials:
      GET https://opencollective.com/{handle}
      Keyless! Shows org/personal financials if public
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def financial_intel(client: Client, seed: str) -> ModuleResult:
    """Financial intelligence: ENS, Gitcoin, BuyMeACoffee, Coindrop, Patreon."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="financial_intel: no handle")

    findings: list[Finding] = []

    # 1. ENS (Ethereum Name Service) — {handle}.eth text records
    try:
        ens_data = await client.get_json(
            "https://api.ens.domains/u/" + handle + ".eth",
        )
        if isinstance(ens_data, dict) and ens_data:
            eth_address = ens_data.get("address") or ""
            twitter = ens_data.get("twitter") or ""
            email = ens_data.get("email") or ""
            url = ens_data.get("url") or ""
            avatar = ens_data.get("avatar") or ""
            description = ens_data.get("description") or ""

            if eth_address:
                findings.append(Finding(
                    kind="account", source="financial_intel",
                    title="ENS: " + handle + ".eth → " + eth_address[:10] + "...",
                    url="https://app.ens.domains/name/" + handle + ".eth",
                    snippet="ENS: " + handle + ".eth address=" + eth_address[:42]
                            + " twitter=" + twitter,
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "ens",
                          "value": handle + ".eth"},
                ))

                if twitter:
                    findings.append(Finding(
                        kind="signal", source="financial_intel",
                        title="ENS → Twitter: @" + twitter,
                        url="https://twitter.com/" + twitter,
                        snippet="ENS text record twitter=" + twitter,
                        evidence="api_check", tier=1,
                        data={"class": "account", "platform": "twitter",
                              "value": twitter},
                        emit_lead={"kind": "handle", "value": twitter},
                    ))

                if email:
                    findings.append(Finding(
                        kind="identity", source="financial_intel",
                        title="ENS → email: " + email,
                        url="https://app.ens.domains/name/" + handle + ".eth",
                        snippet="ENS text record email=" + email,
                        evidence="api_check", tier=1,
                        data={"class": "email", "value": email},
                        emit_lead={"kind": "email", "value": email},
                    ))
    except Exception:
        pass

    # 2. Gitcoin grants profile (keyless)
    try:
        gc_data = await client.get_json(
            "https://gitcoin.co/api/v0.1/profile/" + handle,
        )
        if isinstance(gc_data, dict) and gc_data.get("github_handle"):
            total_earned = gc_data.get("total_earned") or 0
            total_funded = gc_data.get("total_funded") or 0
            keywords = gc_data.get("keywords") or []

            if total_earned or total_funded:
                findings.append(Finding(
                    kind="account", source="financial_intel",
                    title="Gitcoin: @" + handle + " earned=" + str(round(total_earned, 2))
                          + " funded=" + str(round(total_funded, 2)),
                    url="https://gitcoin.co/profile/" + handle,
                    snippet="Gitcoin: earned=" + str(total_earned)
                            + " funded=" + str(total_funded)
                            + " keywords=" + str(keywords[:3]),
                    evidence="api_check", tier=1,
                    data={"class": "account", "platform": "gitcoin"},
                ))
    except Exception:
        pass

    # 3. BuyMeACoffee
    try:
        bmc_resp = await client.get(
            "https://www.buymeacoffee.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bmc_resp.status_code == 200:
            html = bmc_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{2,80})"', html)
            if og_title_m:
                bmc_title = og_title_m.group(1).strip()
                # "Name - Buy Me a Coffee" → extract Name
                name_m = re.match(r'^([^-|@]+?)(?:\s*[-|@-])', bmc_title)
                bmc_name = name_m.group(1).strip() if name_m else ""

                if bmc_name and "buymeacoffee" not in bmc_name.lower():
                    findings.append(Finding(
                        kind="account", source="financial_intel",
                        title="BuyMeACoffee: " + bmc_name,
                        url="https://www.buymeacoffee.com/" + handle,
                        snippet="BuyMeACoffee: " + bmc_title[:80],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "buymeacoffee"},
                    ))

                    if bmc_name.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="financial_intel",
                            title="BuyMeACoffee real name: " + bmc_name,
                            url="https://www.buymeacoffee.com/" + handle,
                            snippet="BuyMeACoffee: name=" + bmc_name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": bmc_name},
                        ))
    except Exception:
        pass

    # 4. Coindrop.to
    try:
        cd_resp = await client.get(
            "https://coindrop.to/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cd_resp.status_code == 200:
            html = cd_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{2,80})"', html)
            if og_title_m and "coindrop" not in og_title_m.group(1).lower():
                cd_title = og_title_m.group(1).strip()
                findings.append(Finding(
                    kind="account", source="financial_intel",
                    title="Coindrop: " + cd_title[:60],
                    url="https://coindrop.to/" + handle,
                    snippet="Coindrop crypto payments: " + cd_title,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "coindrop"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="financial_intel: no financial profiles for: " + handle)
    return ModuleResult(findings=findings)
