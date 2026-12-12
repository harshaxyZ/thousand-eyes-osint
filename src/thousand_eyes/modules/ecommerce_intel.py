"""E-commerce & marketplace intelligence — public seller/buyer profiles.

Covers: eBay, Amazon Seller, Etsy, Depop, Poshmark, Mercari, Vinted,
Grailed, StockX, Craigslist, Gumtree, OLX, Flipkart, Shopee, Lazada.

All sources are public-facing seller/member profile pages.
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
# 1. eBay seller profile
# ---------------------------------------------------------------------------
async def ebay_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """eBay seller profile: https://www.ebay.com/usr/{handle}"""
        h = _h(seed)
        url = f"https://www.ebay.com/usr/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Look for feedback count as existence signal
        feedback_m = re.search(r'(\d[\d,]+)\s*(?:feedback|ratings?)', r.text, re.I)
        title = _strip(_og(r.text), " | eBay", " - eBay")
        if not title and not feedback_m:
            return ModuleResult()
        display = title or h
        snippet = f"eBay seller: {display}"
        if feedback_m:
            snippet += f" [{feedback_m.group(1)} feedback]"
        return ModuleResult(findings=[Finding(
            kind="account", source="ebay_intel",
            title=f"eBay: {h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ebay", "value": h, "url": url,
                  "display_name": display,
                  "feedback_count": feedback_m.group(1) if feedback_m else ""},
        )])


    # ---------------------------------------------------------------------------
    # 2. Amazon Seller
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def amazon_seller_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Amazon marketplace seller: https://www.amazon.com/sp?seller={handle}"""
        h = _h(seed)
        url = f"https://www.amazon.com/sp?seller={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Amazon", " - Amazon")
        if not title or h not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="amazon_seller_intel",
            title=f"Amazon Seller: {h}",
            url=url,
            snippet=f"Amazon marketplace seller: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "amazon_seller", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 3. Etsy
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def etsy_intel(client: Client, seed: str) -> ModuleResult:
    """Etsy shop/member: https://www.etsy.com/shop/{handle} and /people/{handle}"""
    h = _h(seed)
    findings: list[Finding] = []
    for url in [f"https://www.etsy.com/shop/{h}", f"https://www.etsy.com/people/{h}"]:
        r = await client.get(url, headers=_UA)
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " | Etsy", " - Etsy")
            if title and h in title.lower():
                findings.append(Finding(
                    kind="account", source="etsy_intel",
                    title=f"Etsy: {h}",
                    url=url,
                    snippet=f"Etsy profile: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "etsy", "value": h, "url": url, "display_name": title},
                ))
                break
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 4. Depop
# ---------------------------------------------------------------------------

async def depop_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Depop seller profile: https://www.depop.com/{handle}/"""
        h = _h(seed)
        url = f"https://www.depop.com/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Depop", " - Depop")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="depop_intel",
            title=f"Depop: {h}",
            url=url,
            snippet=f"Depop seller: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "depop", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 5. Poshmark
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def poshmark_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Poshmark closet: https://poshmark.com/closet/{handle}"""
        h = _h(seed)
        url = f"https://poshmark.com/closet/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Poshmark", " - Poshmark")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="poshmark_intel",
            title=f"Poshmark: {h}",
            url=url,
            snippet=f"Poshmark closet: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "poshmark", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 6. Mercari
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def mercari_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Mercari seller: https://www.mercari.com/u/{handle}/"""
        h = _h(seed)
        url = f"https://www.mercari.com/u/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Mercari", " - Mercari")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mercari_intel",
            title=f"Mercari: {h}",
            url=url,
            snippet=f"Mercari seller profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mercari", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 7. Vinted
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def vinted_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Vinted member: https://www.vinted.com/member/{handle}"""
        h = _h(seed)
        url = f"https://www.vinted.com/member/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Vinted", " - Vinted")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vinted_intel",
            title=f"Vinted: {h}",
            url=url,
            snippet=f"Vinted member profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vinted", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 8. Grailed
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def grailed_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Grailed menswear marketplace: https://www.grailed.com/{handle}"""
        h = _h(seed)
        url = f"https://www.grailed.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Grailed", " - Grailed")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="grailed_intel",
            title=f"Grailed: {h}",
            url=url,
            snippet=f"Grailed seller profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "grailed", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 9. StockX
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def stockx_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """StockX seller profile: https://stockx.com/profile/{handle}/selling"""
        h = _h(seed)
        url = f"https://stockx.com/profile/{h}/selling"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | StockX", " - StockX")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="stockx_intel",
            title=f"StockX: {h}",
            url=url,
            snippet=f"StockX seller: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "stockx", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 10. Gumtree
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def gumtree_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Gumtree seller profile: https://www.gumtree.com/profile/{handle}"""
        h = _h(seed)
        url = f"https://www.gumtree.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Gumtree", " - Gumtree")
        if not title or h not in title.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="gumtree_intel",
            title=f"Gumtree: {h}",
            url=url,
            snippet=f"Gumtree seller profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "gumtree", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 11. OLX
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def olx_intel(client: Client, seed: str) -> ModuleResult:
    """OLX marketplace profile: https://www.olx.in/profile/{handle}/"""
    h = _h(seed)
    findings: list[Finding] = []
    for url in [f"https://www.olx.in/profile/{h}/", f"https://www.olx.com/profile/{h}/"]:
        r = await client.get(url, headers=_UA)
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " | OLX", " - OLX")
            if title and h in title.lower():
                findings.append(Finding(
                    kind="account", source="olx_intel",
                    title=f"OLX: {h}",
                    url=url,
                    snippet=f"OLX marketplace profile: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "olx", "value": h, "url": url, "display_name": title},
                ))
                break
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 12. Flipkart Seller
# ---------------------------------------------------------------------------

async def flipkart_seller_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Flipkart seller profile: https://www.flipkart.com/seller?pid={handle}"""
        h = _h(seed)
        url = f"https://www.flipkart.com/seller?pid={h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Flipkart", " - Flipkart")
        if not title or h not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="flipkart_seller_intel",
            title=f"Flipkart Seller: {h}",
            url=url,
            snippet=f"Flipkart seller profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "flipkart_seller", "value": h, "url": url, "display_name": title},
        )])


    # ---------------------------------------------------------------------------
    # 13. Shopee
    # ---------------------------------------------------------------------------
    except Exception:
        return ModuleResult()

async def shopee_intel(client: Client, seed: str) -> ModuleResult:
    """Shopee seller: https://shopee.sg/{handle} and shopee.com/{handle}"""
    h = _h(seed)
    findings: list[Finding] = []
    for url in [f"https://shopee.sg/{h}", f"https://shopee.com/{h}"]:
        r = await client.get(url, headers=_UA)
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " | Shopee", " - Shopee")
            if title and h in title.lower():
                findings.append(Finding(
                    kind="account", source="shopee_intel",
                    title=f"Shopee: {h}",
                    url=url,
                    snippet=f"Shopee seller profile: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "shopee", "value": h, "url": url, "display_name": title},
                ))
                break
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 14. Lazada
# ---------------------------------------------------------------------------

async def lazada_intel(client: Client, seed: str) -> ModuleResult:
    """Lazada seller: https://www.lazada.sg/shop/{handle}/ or lazada.com.my/shop/"""
    h = _h(seed)
    findings: list[Finding] = []
    for url in [
        f"https://www.lazada.sg/shop/{h}/",
        f"https://www.lazada.com.my/shop/{h}/",
        f"https://www.lazada.co.th/shop/{h}/",
    ]:
        r = await client.get(url, headers=_UA)
        if r.status_code == 200 and len(r.text) > 500:
            title = _strip(_og(r.text), " | Lazada", " - Lazada")
            if title and h in title.lower():
                findings.append(Finding(
                    kind="account", source="lazada_intel",
                    title=f"Lazada: {h}",
                    url=url,
                    snippet=f"Lazada seller profile: {title}",
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "lazada", "value": h, "url": url, "display_name": title},
                ))
                break
    return ModuleResult(findings=findings)


# ---------------------------------------------------------------------------
# 15. Craigslist (username search)
# ---------------------------------------------------------------------------

async def craigslist_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Craigslist username search: https://accounts.craigslist.org/login/home/{handle}"""
        h = _h(seed)
        url = f"https://www.craigslist.org/about/scammer/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Craigslist doesn't have public profile pages, so look for name in page
        title = _strip(_og(r.text), " - craigslist", " | craigslist")
        if not title or h not in r.text.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="craigslist_intel",
            title=f"Craigslist: {h}",
            url=url,
            snippet=f"Craigslist username found: {title}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "craigslist", "value": h, "url": url},
        )])
    except Exception:
        return ModuleResult()

