"""Cryptocurrency platform intelligence — Coinbase, Crypto.com, Binance, Etherscan.

Crypto platform profiles can link a handle to a real identity or wallet address.
Focus: handle → identity linking via public crypto payment pages and profiles.

Sources (all keyless):
  1. Coinbase Pay profile (keyless!):
     GET https://pay.coinbase.com/{handle}
     200 = profile exists; og:title has display name + crypto address

  2. Crypto.com public profile (keyless!):
     GET https://crypto.com/{handle}
     200 = profile exists; og:title or JSON metadata

  3. Binance Feed profile (keyless!):
     GET https://www.binance.com/en/feed/profile/{handle}
     200 = profile exists; og:title or username in page

  4. Etherscan name search (keyless!):
     GET https://etherscan.io/search?f=1&q={handle}
     Shows ENS names and labelled addresses matching the handle
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


async def cryptocurrency_intel(client: Client, seed: str) -> ModuleResult:
    """Crypto identity intel: Coinbase Pay (name!), Crypto.com, Binance Feed, Etherscan."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="cryptocurrency_intel: no handle")

    findings: list[Finding] = []

    # 1. Coinbase Pay profile
    try:
        cb_resp = await client.get(
            "https://pay.coinbase.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cb_resp.status_code == 200:
            html = cb_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og = m.group(1).strip() if m else ""
            # Look for display name or handle confirmation
            name = re.sub(r'\s*[-–|]\s*Coinbase.*$', '', og, flags=re.IGNORECASE).strip()
            # Extract wallet address if present
            addr_m = re.search(r'0x[a-fA-F0-9]{40}', html)
            wallet = addr_m.group(0) if addr_m else ""
            # Also check for ENS names
            ens_m = re.search(r'["\s]([a-z0-9-]+\.eth)["\s]', html)
            ens = ens_m.group(1) if ens_m else ""
            if name and "coinbase" not in name.lower() and len(name) > 1:
                findings.append(Finding(
                    kind="identity", source="cryptocurrency_intel",
                    title="Coinbase Pay: @" + handle + " → " + name
                          + (" (ENS: " + ens + ")" if ens else "")
                          + (" wallet=" + wallet[:10] + "..." if wallet else ""),
                    url="https://pay.coinbase.com/" + handle,
                    snippet="Coinbase Pay: handle=" + handle + " name=" + name
                            + (" ens=" + ens if ens else "")
                            + (" wallet=" + wallet if wallet else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "coinbase",
                          "value": handle, "real_name": name,
                          "wallet": wallet, "ens": ens},
                ))
            elif len(html) > 500:
                findings.append(Finding(
                    kind="account", source="cryptocurrency_intel",
                    title="Coinbase Pay: profile exists for @" + handle,
                    url="https://pay.coinbase.com/" + handle,
                    snippet="Coinbase Pay: profile page found for handle=" + handle,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "coinbase",
                          "value": handle, "wallet": wallet},
                ))
    except Exception:
        pass

    # 2. Crypto.com public profile
    try:
        cdc_resp = await client.get(
            "https://crypto.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cdc_resp.status_code == 200:
            html2 = cdc_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og2 = m2.group(1).strip() if m2 else ""
            name2 = re.sub(r'\s*[-–|]\s*Crypto\.com.*$', '', og2, flags=re.IGNORECASE).strip()
            if name2 and "crypto" not in name2.lower() and name2.lower() != handle and len(name2) > 2:
                findings.append(Finding(
                    kind="identity", source="cryptocurrency_intel",
                    title="Crypto.com: @" + handle + " → " + name2,
                    url="https://crypto.com/" + handle,
                    snippet="Crypto.com: handle=" + handle + " name=" + name2,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "crypto_com",
                          "value": handle, "real_name": name2},
                ))
            elif len(html2) > 500 and handle.lower() in html2.lower():
                findings.append(Finding(
                    kind="account", source="cryptocurrency_intel",
                    title="Crypto.com: @" + handle + " profile found",
                    url="https://crypto.com/" + handle,
                    snippet="Crypto.com: profile page exists for handle=" + handle,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "crypto_com", "value": handle},
                ))
    except Exception:
        pass

    # 3. Binance Feed profile
    try:
        bn_resp = await client.get(
            "https://www.binance.com/en/feed/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bn_resp.status_code == 200:
            html3 = bn_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og3 = m3.group(1).strip() if m3 else ""
            name3 = re.sub(r'\s*[-–|]\s*Binance.*$', '', og3, flags=re.IGNORECASE).strip()
            # Also look for displayName in JSON
            dn_m = re.search(r'"displayName"\s*:\s*"([^"]{2,60})"', html3)
            display3 = dn_m.group(1) if dn_m else ""
            final_name3 = name3 if (name3 and name3.lower() != handle) else display3
            if final_name3 and "binance" not in final_name3.lower() and len(final_name3) > 2:
                findings.append(Finding(
                    kind="identity", source="cryptocurrency_intel",
                    title="Binance Feed: @" + handle + " → " + final_name3,
                    url="https://www.binance.com/en/feed/profile/" + handle,
                    snippet="Binance Feed: handle=" + handle + " name=" + final_name3,
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "binance",
                          "value": handle, "real_name": final_name3},
                ))
            elif len(html3) > 500:
                findings.append(Finding(
                    kind="account", source="cryptocurrency_intel",
                    title="Binance Feed: profile found for @" + handle,
                    url="https://www.binance.com/en/feed/profile/" + handle,
                    snippet="Binance Feed: profile page exists for handle=" + handle,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "binance", "value": handle},
                ))
    except Exception:
        pass

    # 4. Etherscan address/ENS search
    try:
        es_resp = await client.get(
            "https://etherscan.io/search",
            params={"f": "1", "q": handle},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if es_resp.status_code == 200:
            html4 = es_resp.text
            # Look for labelled addresses
            addr_m = re.findall(r'0x[a-fA-F0-9]{40}', html4)
            ens_m = re.findall(r'["\s>]([a-z0-9-]+\.eth)[<"\s]', html4)
            # Named labels
            label_m = re.search(r'title="([^"]{5,80})"[^>]*>\s*' + re.escape(handle), html4, re.IGNORECASE)
            label = label_m.group(1).strip() if label_m else ""
            if addr_m or ens_m:
                addrs = list(dict.fromkeys(addr_m[:3]))
                ens_names = list(dict.fromkeys(ens_m[:3]))
                findings.append(Finding(
                    kind="signal", source="cryptocurrency_intel",
                    title="Etherscan: " + handle + " matches"
                          + (" ENS=" + ", ".join(ens_names) if ens_names else "")
                          + (" addr=" + addrs[0][:12] + "..." if addrs else ""),
                    url="https://etherscan.io/search?f=1&q=" + quote(handle),
                    snippet="Etherscan: handle=" + handle
                            + (" ens=" + str(ens_names) if ens_names else "")
                            + (" addresses=" + str(addrs) if addrs else ""),
                    evidence="page_check", tier=2,
                    data={"class": "signal", "platform": "etherscan",
                          "value": handle,
                          "addresses": addrs,
                          "ens": ens_names},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="cryptocurrency_intel: no crypto profiles found for @" + handle)
    return ModuleResult(findings=findings)
