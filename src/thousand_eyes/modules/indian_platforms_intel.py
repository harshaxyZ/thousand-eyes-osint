"""Indian regional platform intelligence — 15 arms.

Covers India-specific social, job, e-commerce, food, and payment platforms
that are largely invisible to global OSINT tools but reveal real names,
profile photos, and professional/consumer identity signals.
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
        title = re.sub(r"\s*[|–-]\s*" + re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


# ---------------------------------------------------------------------------
# 1. moj_intel — Moj short video (India's TikTok alternative)
# ---------------------------------------------------------------------------
async def moj_intel(client: Client, seed: str) -> ModuleResult:
    """Moj short video platform (India): profile presence check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://mojapp.in/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Moj", "- Moj", "Moj")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="moj_intel",
            title=f"Moj: @{h} ({title})",
            url=url,
            snippet=f"Moj short video: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "moj", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. josh_intel — Josh short video
# ---------------------------------------------------------------------------
async def josh_intel(client: Client, seed: str) -> ModuleResult:
    """Josh short video platform (India)."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.josh.app/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Josh", "- Josh", "Josh")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="josh_intel",
            title=f"Josh: @{h} ({title})",
            url=url,
            snippet=f"Josh short video: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "josh", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. sharechat_intel — ShareChat
# ---------------------------------------------------------------------------
async def sharechat_intel(client: Client, seed: str) -> ModuleResult:
    """ShareChat social media platform (India)."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://sharechat.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| ShareChat", "- ShareChat", "ShareChat")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="sharechat_intel",
            title=f"ShareChat: @{h} ({title})",
            url=url,
            snippet=f"ShareChat: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "sharechat", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. koo_intel — Koo (Indian Twitter alternative)
# ---------------------------------------------------------------------------
async def koo_intel(client: Client, seed: str) -> ModuleResult:
    """Koo microblogging platform (India)."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.koo.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Koo", "- Koo", "Koo App")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="koo_intel",
            title=f"Koo: @{h} ({title})",
            url=url,
            snippet=f"Koo microblog: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "koo", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. naukri_intel — Naukri.com job profile
# ---------------------------------------------------------------------------
async def naukri_intel(client: Client, seed: str) -> ModuleResult:
    """Naukri.com Indian job profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.naukri.com/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "- Naukri.com", "| Naukri.com", "Naukri.com", "Profile")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="identity", source="naukri_intel",
            title=f"Naukri: {h} → {title}",
            url=url,
            snippet=f"Naukri job profile: handle={h} name={title}",
            evidence="profile_page", tier=1,
            data={"class": "identity", "platform": "naukri", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. shine_intel — Shine.com job profile
# ---------------------------------------------------------------------------
async def shine_intel(client: Client, seed: str) -> ModuleResult:
    """Shine.com Indian job portal profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.shine.com/profiles/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "- Shine.com", "| Shine", "Shine")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="identity", source="shine_intel",
            title=f"Shine.com: {h} → {title}",
            url=url,
            snippet=f"Shine.com job profile: handle={h} name={title}",
            evidence="profile_page", tier=1,
            data={"class": "identity", "platform": "shine", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. 99acres_intel — 99Acres property profile
# ---------------------------------------------------------------------------
async def acres_99_intel(client: Client, seed: str) -> ModuleResult:
    """99Acres property platform India: seller/agent profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.99acres.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "- 99acres.com", "| 99Acres", "99acres")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="identity", source="acres_99_intel",
            title=f"99Acres: {h} → {title}",
            url=url,
            snippet=f"99Acres property: handle={h} name={title}",
            evidence="profile_page", tier=1,
            data={"class": "identity", "platform": "acres_99", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. magicbricks_intel — MagicBricks property
# ---------------------------------------------------------------------------
async def magicbricks_intel(client: Client, seed: str) -> ModuleResult:
    """MagicBricks property platform India: seller/agent profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.magicbricks.com/agents/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "- MagicBricks", "| MagicBricks", "MagicBricks")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="identity", source="magicbricks_intel",
            title=f"MagicBricks: {h} → {title}",
            url=url,
            snippet=f"MagicBricks property agent: handle={h} name={title}",
            evidence="profile_page", tier=1,
            data={"class": "identity", "platform": "magicbricks", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. flipkart_profile_intel — Flipkart user profile
# ---------------------------------------------------------------------------
async def flipkart_profile_intel(client: Client, seed: str) -> ModuleResult:
    """Flipkart e-commerce user profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.flipkart.com/profiles/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Flipkart", "- Flipkart", "Flipkart")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="flipkart_profile_intel",
            title=f"Flipkart: @{h} ({title})",
            url=url,
            snippet=f"Flipkart user profile: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "flipkart", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. meesho_intel — Meesho seller profile
# ---------------------------------------------------------------------------
async def meesho_intel(client: Client, seed: str) -> ModuleResult:
    """Meesho social commerce seller profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.meesho.com/supplier/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Meesho", "- Meesho", "Meesho")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="meesho_intel",
            title=f"Meesho seller: {h} ({title})",
            url=url,
            snippet=f"Meesho seller: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "meesho", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. snapdeal_intel — Snapdeal seller
# ---------------------------------------------------------------------------
async def snapdeal_intel(client: Client, seed: str) -> ModuleResult:
    """Snapdeal marketplace seller profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.snapdeal.com/seller/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Snapdeal", "- Snapdeal", "Snapdeal")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="snapdeal_intel",
            title=f"Snapdeal seller: {h} ({title})",
            url=url,
            snippet=f"Snapdeal seller: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "snapdeal", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. zomato_profile_intel — Zomato food user
# ---------------------------------------------------------------------------
async def zomato_profile_intel(client: Client, seed: str) -> ModuleResult:
    """Zomato food delivery user profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.zomato.com/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Zomato", "- Zomato", "Zomato")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zomato_profile_intel",
            title=f"Zomato: @{h} ({title})",
            url=url,
            snippet=f"Zomato food user: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zomato", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. swiggy_intel — Swiggy food profile
# ---------------------------------------------------------------------------
async def swiggy_intel(client: Client, seed: str) -> ModuleResult:
    """Swiggy food delivery user profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.swiggy.com/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Swiggy", "- Swiggy", "Swiggy")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="swiggy_intel",
            title=f"Swiggy: @{h} ({title})",
            url=url,
            snippet=f"Swiggy food user: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "swiggy", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. paytm_intel — Paytm merchant profile
# ---------------------------------------------------------------------------
async def paytm_intel(client: Client, seed: str) -> ModuleResult:
    """Paytm fintech/merchant profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://paytm.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Paytm", "- Paytm", "Paytm")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="paytm_intel",
            title=f"Paytm: {h} ({title})",
            url=url,
            snippet=f"Paytm merchant: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "paytm", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. phonepe_intel — PhonePe merchant profile
# ---------------------------------------------------------------------------
async def phonepe_intel(client: Client, seed: str) -> ModuleResult:
    """PhonePe UPI payment merchant profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://business.phonepe.com/merchant/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| PhonePe", "- PhonePe", "PhonePe")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="phonepe_intel",
            title=f"PhonePe merchant: {h} ({title})",
            url=url,
            snippet=f"PhonePe merchant: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "phonepe", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()
