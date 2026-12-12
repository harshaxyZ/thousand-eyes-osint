"""Fintech & crypto-exchange intelligence — public profiles and portfolios.

Covers: Cash App, Venmo, PayPal.me, Revolut, Wise, Robinhood, Coinbase,
Binance Feed, Kraken, Crypto.com, DeBank, Zapper, Zerion, Gitcoin, Uniswap.

All sources are public-facing profile pages or keyless JSON APIs.
No private data is accessed.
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


# ---------------------------------------------------------------------------
# 1. Cash App
# ---------------------------------------------------------------------------
async def cashapp_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Cash App public profile: https://cash.app/${handle}"""
        h = _h(seed)
        url = f"https://cash.app/${h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Cash App", " - Cash App")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="cashapp_intel",
            title=f"Cash App: ${h}",
            url=url,
            snippet=f"Cash App profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "cashapp", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 2. Venmo
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def venmo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Venmo public profile: https://account.venmo.com/u/{handle}"""
        h = _h(seed)
        url = f"https://account.venmo.com/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Venmo", " - Venmo")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="venmo_intel",
            title=f"Venmo: {h}",
            url=url,
            snippet=f"Venmo profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "venmo", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 3. PayPal.me
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def paypal_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """PayPal.me profile: https://www.paypal.me/{handle}"""
        h = _h(seed)
        url = f"https://www.paypal.me/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | PayPal", " - PayPal")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="paypal_intel",
            title=f"PayPal.me: {h}",
            url=url,
            snippet=f"PayPal.me profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "paypal", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 4. Revolut
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def revolut_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Revolut payment link: https://revolut.me/{handle}"""
        h = _h(seed)
        url = f"https://revolut.me/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Revolut", " - Revolut")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="revolut_intel",
            title=f"Revolut: {h}",
            url=url,
            snippet=f"Revolut payment link: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "revolut", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 5. Wise (TransferWise)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def wise_intel(client: Client, seed: str) -> ModuleResult:
    """Wise public profile: https://wise.com/@{handle} and invite link."""
    h = _h(seed)
    findings: list[Finding] = []
    for url in [f"https://wise.com/@{h}", f"https://wise.com/invite/u/{h}"]:
        r = await client.get(url, headers=_UA)
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " | Wise", " - Wise")
            if title and h in title.lower():
                findings.append(Finding(
                    kind="account", source="wise_intel",
                    title=f"Wise: {h}",
                    url=url,
                    snippet=f"Wise profile: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "wise", "value": h, "url": url, "display_name": title},
                ))
                break
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 6. Robinhood
# ---------------------------------------------------------------------------

async def robinhood_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Robinhood profile: https://robinhood.com/{handle}"""
        h = _h(seed)
        url = f"https://robinhood.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Robinhood", " - Robinhood")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="robinhood_intel",
            title=f"Robinhood: {h}",
            url=url,
            snippet=f"Robinhood profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "robinhood", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 7. Coinbase
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def coinbase_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Coinbase public profile: https://www.coinbase.com/@{handle}"""
        h = _h(seed)
        url = f"https://www.coinbase.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Coinbase", " - Coinbase")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="coinbase_intel",
            title=f"Coinbase: {h}",
            url=url,
            snippet=f"Coinbase profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "coinbase", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 8. Binance Feed
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def binance_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Binance Feed profile: https://www.binance.com/en/feed/profile/{handle}"""
        h = _h(seed)
        url = f"https://www.binance.com/en/feed/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Binance", " - Binance")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="binance_intel",
            title=f"Binance Feed: {h}",
            url=url,
            snippet=f"Binance Feed profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "binance", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 9. Kraken
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def kraken_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Kraken exchange profile: https://www.kraken.com/u/{handle}"""
        h = _h(seed)
        url = f"https://www.kraken.com/u/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Kraken", " - Kraken")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="kraken_intel",
            title=f"Kraken: {h}",
            url=url,
            snippet=f"Kraken profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "kraken", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 10. Crypto.com
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def crypto_com_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Crypto.com profile: https://crypto.com/exchange/trade/{handle}"""
        h = _h(seed)
        url = f"https://crypto.com/exchange/user/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Crypto.com", " - Crypto.com")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="crypto_com_intel",
            title=f"Crypto.com: {h}",
            url=url,
            snippet=f"Crypto.com profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "crypto_com", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 11. DeBank (DeFi portfolio — JSON API)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def debank_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """DeBank DeFi portfolio: https://debank.com/profile/{address}
        Also uses keyless JSON API: https://api.debank.com/user/addr?addr={address}
        """
        h = _h(seed)
        findings: list[Finding] = []

        # Try page first (works for handles + addresses)
        url = f"https://debank.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " | DeBank", " - DeBank")
            if title and (h in title.lower() or "debank" in title.lower()):
                findings.append(Finding(
                    kind="account", source="debank_intel",
                    title=f"DeBank: {h}",
                    url=url,
                    snippet=f"DeBank DeFi portfolio: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "debank", "value": h, "url": url},
                ))

        # Also try JSON API if looks like ETH address
        if re.match(r'^0x[0-9a-fA-F]{40}$', h):
            try:
                api_url = f"https://api.debank.com/user/addr?addr={h}"
                data = await client.get_json(api_url)
                if isinstance(data, dict) and data.get("data"):
                    user = data["data"].get("user") or {}
                    desc = user.get("desc") or ""
                    if desc or user.get("id"):
                        findings.append(Finding(
                            kind="identity", source="debank_intel",
                            title=f"DeBank ETH: {h[:12]}...",
                            url=url,
                            snippet=f"DeBank JSON: addr={h[:12]}... desc={desc[:60]}",
                            evidence="api_check", tier=1,
                            data={"class": "identity", "platform": "debank", "value": h},
                        ))
            except Exception:
                pass

        return ModuleResult(findings=findings)


    # ---------------------------------------------------------------------------
    # 12. Zapper
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def zapper_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Zapper DeFi portfolio: https://zapper.xyz/{handle}"""
        h = _h(seed)
        url = f"https://zapper.xyz/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Zapper", " - Zapper")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zapper_intel",
            title=f"Zapper: {h}",
            url=url,
            snippet=f"Zapper DeFi portfolio: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zapper", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 13. Zerion
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def zerion_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Zerion DeFi portfolio: https://app.zerion.io/{handle}/overview"""
        h = _h(seed)
        url = f"https://app.zerion.io/{h}/overview"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Zerion", " - Zerion")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zerion_intel",
            title=f"Zerion: {h}",
            url=url,
            snippet=f"Zerion DeFi overview: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zerion", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 14. Gitcoin (DeFi / open-source funding)
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def gitcoin_profile_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Gitcoin profile: https://gitcoin.co/{handle}"""
        h = _h(seed)
        url = f"https://gitcoin.co/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Gitcoin", " - Gitcoin")
        if not title or "gitcoin" not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gitcoin_profile_intel",
            title=f"Gitcoin: {h}",
            url=url,
            snippet=f"Gitcoin open-source funding: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gitcoin", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 15. Uniswap / ENS wallet identity
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def uniswap_intel(client: Client, seed: str) -> ModuleResult:
    """Uniswap wallet profile via ENS: https://app.uniswap.org/swap/{handle}
    Also checks ENS resolve for DeFi wallet identity.
    """
    h = _h(seed)
    findings: list[Finding] = []

    # Try Uniswap user page
    url = f"https://app.uniswap.org/swap"
    # Uniswap is a SPA — check address-based explore page instead
    if re.match(r'^0x[0-9a-fA-F]{40}$', h):
        explore_url = f"https://app.uniswap.org/explore/addresses/{h}"
        r = await client.get(explore_url, headers=_UA)
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " | Uniswap", " - Uniswap")
            if title:
                findings.append(Finding(
                    kind="account", source="uniswap_intel",
                    title=f"Uniswap address: {h[:12]}...",
                    url=explore_url,
                    snippet=f"Uniswap DeFi address: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "uniswap", "value": h, "url": explore_url},
                ))

    # ENS resolve for .eth names
    ens_name = h if h.endswith(".eth") else f"{h}.eth"
    try:
        ens_data = await client.get_json(f"https://api.ensideas.com/ens/resolve/{ens_name}")
        if isinstance(ens_data, dict) and ens_data.get("address"):
            address = ens_data.get("address", "")
            findings.append(Finding(
                kind="identity", source="uniswap_intel",
                title=f"ENS/DeFi: {ens_name} → {address[:12]}...",
                url=f"https://app.ens.domains/name/{ens_name}",
                snippet=f"ENS wallet: name={ens_name} addr={address[:12]}...",
                evidence="api_check", tier=1,
                data={"class": "identity", "platform": "ens", "value": ens_name, "address": address},
            ))
    except Exception:
        pass

    return ModuleResult(findings=findings)

