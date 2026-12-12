"""Blockchain, Web3, crypto, and DeFi platform intelligence.

Web3 and NFT platforms expose creator identities, wallet activity, and DAO participation.

Sources:
  1. Etherscan address page (keyless!):
     GET https://etherscan.io/address/{address}
     og:title: "{address} | Etherscan"

  2. OpenSea NFT profile (keyless!):
     GET https://opensea.io/{handle}
     og:title: "{Full Name} | OpenSea"

  3. Rarible creator (keyless!):
     GET https://rarible.com/{handle}
     og:title: "{Full Name} | Rarible"

  4. Foundation.app NFT artist (keyless!):
     GET https://foundation.app/@{handle}
     og:title: "{Full Name} | Foundation"

  5. SuperRare artist (keyless!):
     GET https://superrare.com/{handle}
     og:title: "{Full Name} | SuperRare"

  6. Nifty Gateway (keyless!):
     GET https://www.niftygateway.com/@{handle}
     og:title: "{Full Name}"

  7. Zora NFT (keyless!):
     GET https://zora.co/@{handle}
     og:title: "{Full Name} | Zora"

  8. Lens Protocol (JSON API — keyless!):
     GET https://api.lens.xyz/profile/handle/{handle}
     Returns: name, handle, bio — REAL NAME!

  9. Mirror.xyz writer (keyless!):
     GET https://mirror.xyz/{handle}
     og:title: "{Full Name} – Mirror"

  10. Paragraph.xyz web3 newsletter (keyless!):
      GET https://paragraph.xyz/@{handle}
      og:title: "{Full Name} | Paragraph"

  11. Gitcoin grant funder (keyless!):
      GET https://www.gitcoin.co/grants/explorer/?search={handle}
      og:title: Gitcoin Grants | Gitcoin

  12. Dework DAO task contributor (keyless!):
      GET https://app.dework.xyz/profile/{handle}
      og:title: "{Full Name} | Dework"

  13. Coordinape DAO team (keyless!):
      GET https://coordinape.com/{handle}
      og:title: "{Full Name}"

  14. Guild.xyz community (keyless!):
      GET https://guild.xyz/{handle}
      og:title: "{Full Name} | Guild"

  15. Snapshot governance voter (keyless!):
      GET https://snapshot.org/#/profile/{handle}
      og:title: "{Full Name}"

STRATEGY: Lens Protocol JSON (real identity!), Etherscan (wallet activity), OpenSea (NFT profile),
          Mirror.xyz (web3 writer), Zora (creator), DAO tools (Dework, Coordinape, Snapshot)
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
        html, re.I,
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes: str) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def etherscan_intel(client: Client, seed: str) -> ModuleResult:
    """Etherscan address page: og:title for address/ENS lookup."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="etherscan_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://etherscan.io/address/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Etherscan")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="etherscan_intel",
                    title="Etherscan: " + title,
                    url="https://etherscan.io/address/" + h,
                    snippet="Etherscan address: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "etherscan", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="etherscan_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def opensea_intel(client: Client, seed: str) -> ModuleResult:
    """OpenSea NFT profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="opensea_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://opensea.io/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | OpenSea")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="opensea_intel",
                    title="OpenSea: " + title,
                    url="https://opensea.io/" + h,
                    snippet="OpenSea NFT profile: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "opensea", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="opensea_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def rarible_intel(client: Client, seed: str) -> ModuleResult:
    """Rarible creator profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="rarible_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://rarible.com/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Rarible")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="rarible_intel",
                    title="Rarible: " + title,
                    url="https://rarible.com/" + h,
                    snippet="Rarible creator: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "rarible", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="rarible_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def foundation_intel(client: Client, seed: str) -> ModuleResult:
    """Foundation.app NFT artist profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="foundation_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://foundation.app/@" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Foundation")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="foundation_intel",
                    title="Foundation: " + title,
                    url="https://foundation.app/@" + h,
                    snippet="Foundation NFT artist: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "foundation", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="foundation_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def superrare_intel(client: Client, seed: str) -> ModuleResult:
    """SuperRare artist profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="superrare_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://superrare.com/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | SuperRare")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="superrare_intel",
                    title="SuperRare: " + title,
                    url="https://superrare.com/" + h,
                    snippet="SuperRare artist: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "superrare", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="superrare_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def nifty_gateway_intel(client: Client, seed: str) -> ModuleResult:
    """Nifty Gateway profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="nifty_gateway_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://www.niftygateway.com/@" + h, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="nifty_gateway_intel",
                    title="Nifty Gateway: " + title,
                    url="https://www.niftygateway.com/@" + h,
                    snippet="Nifty Gateway profile: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "niftygateway", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="nifty_gateway_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def zora_intel(client: Client, seed: str) -> ModuleResult:
    """Zora NFT creator profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="zora_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://zora.co/@" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Zora")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="zora_intel",
                    title="Zora: " + title,
                    url="https://zora.co/@" + h,
                    snippet="Zora NFT creator: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "zora", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="zora_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def lens_intel(client: Client, seed: str) -> ModuleResult:
    """Lens Protocol profile via JSON API: name or handle."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="lens_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            "https://api.lens.xyz/profile/handle/" + h,
            headers={"Accept": "application/json", **_UA},
        )
        if r.status_code == 200:
            try:
                data = r.json()
            except Exception:
                data = {}
            if isinstance(data, dict):
                name = data.get("name") or data.get("handle") or ""
                if name and name.lower() != h.lower():
                    findings.append(Finding(
                        kind="account", source="lens_intel",
                        title="Lens Protocol: " + name,
                        url="https://hey.xyz/u/" + h,
                        snippet="Lens Protocol identity: " + name,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "lens", "value": h, "name": name},
                    ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="lens_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def mirror_xyz_intel(client: Client, seed: str) -> ModuleResult:
    """Mirror.xyz web3 writer profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="mirror_xyz_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://mirror.xyz/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " – Mirror")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="mirror_xyz_intel",
                    title="Mirror.xyz: " + title,
                    url="https://mirror.xyz/" + h,
                    snippet="Mirror.xyz writer: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "mirror", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="mirror_xyz_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def paragraph_xyz_intel(client: Client, seed: str) -> ModuleResult:
    """Paragraph.xyz web3 newsletter profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="paragraph_xyz_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://paragraph.xyz/@" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Paragraph")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="paragraph_xyz_intel",
                    title="Paragraph.xyz: " + title,
                    url="https://paragraph.xyz/@" + h,
                    snippet="Paragraph.xyz newsletter: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "paragraph", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="paragraph_xyz_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def gitcoin_intel(client: Client, seed: str) -> ModuleResult:
    """Gitcoin grants explorer: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="gitcoin_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get(
            "https://www.gitcoin.co/grants/explorer/?search=" + h,
            headers=_UA,
        )
        if r.status_code == 200:
            title = _og(r.text)
            if title:
                findings.append(Finding(
                    kind="account", source="gitcoin_intel",
                    title="Gitcoin: " + title,
                    url="https://www.gitcoin.co/grants/explorer/?search=" + h,
                    snippet="Gitcoin grants: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "gitcoin", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="gitcoin_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def dework_intel(client: Client, seed: str) -> ModuleResult:
    """Dework DAO task contributor profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="dework_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://app.dework.xyz/profile/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Dework")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="dework_intel",
                    title="Dework: " + title,
                    url="https://app.dework.xyz/profile/" + h,
                    snippet="Dework DAO contributor: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "dework", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="dework_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def coordinape_intel(client: Client, seed: str) -> ModuleResult:
    """Coordinape DAO team profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="coordinape_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://coordinape.com/" + h, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="coordinape_intel",
                    title="Coordinape: " + title,
                    url="https://coordinape.com/" + h,
                    snippet="Coordinape DAO team: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "coordinape", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="coordinape_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def guild_xyz_intel(client: Client, seed: str) -> ModuleResult:
    """Guild.xyz community profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="guild_xyz_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://guild.xyz/" + h, headers=_UA)
        if r.status_code == 200:
            title = _strip(_og(r.text), " | Guild")
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="guild_xyz_intel",
                    title="Guild.xyz: " + title,
                    url="https://guild.xyz/" + h,
                    snippet="Guild.xyz community: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "guild", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="guild_xyz_intel: no data for " + h)
    return ModuleResult(findings=findings)


async def snapshot_intel(client: Client, seed: str) -> ModuleResult:
    """Snapshot governance voter profile: og:title."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="snapshot_intel: no handle")
    findings: list[Finding] = []
    try:
        r = await client.get("https://snapshot.org/#/profile/" + h, headers=_UA)
        if r.status_code == 200:
            title = _og(r.text)
            if title and title.lower() != h.lower():
                findings.append(Finding(
                    kind="account", source="snapshot_intel",
                    title="Snapshot: " + title,
                    url="https://snapshot.org/#/profile/" + h,
                    snippet="Snapshot governance voter: " + title,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "snapshot", "value": h},
                ))
    except Exception:
        pass
    if not findings:
        return ModuleResult(error="snapshot_intel: no data for " + h)
    return ModuleResult(findings=findings)
