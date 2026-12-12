"""Latin American, Portuguese, Spanish, and Arabic/Middle Eastern platform intelligence.

Covers LATAM marketplaces, Spanish/Portuguese social platforms, and global community
platforms with heavy presence in these regions.

Arms:
  1. mercadolibre_intel  — MercadoLibre seller (Latin America's eBay)
  2. rappi_intel         — Rappi (Colombia/LATAM delivery)
  3. cornershop_intel    — Cornershop (grocery delivery)
  4. olx_intel           — OLX classifieds (Poland/Brazil/India)
  5. enjoei_intel        — Enjoei (Brazilian fashion marketplace)
  6. elo7_intel          — Elo7 (Brazilian handmade marketplace)
  7. ciao_intel          — Ciao (Spanish/Italian review site)
  8. taringa_intel       — Taringa! (Spanish social)
  9. letras_intel        — Letras.com music/lyrics (Brazil)
  10. ifunny_intel       — iFunny meme community
  11. amino_intel        — Amino Apps community platform
  12. wattpad_intel      — Wattpad stories (global)
  13. deviantart_intel   — DeviantArt (also LATAM huge)
  14. twitter_latam_intel — Nitter mirror for handle check
  15. linkedin_latam_intel — LinkedIn profile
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
# 1. MercadoLibre
# ---------------------------------------------------------------------------
async def mercadolibre_intel(client: Client, seed: str) -> ModuleResult:
    """MercadoLibre seller profile (Latin America's eBay)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="mercadolibre_intel: no handle")
    url = f"https://www.mercadolibre.com.br/perfil/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _strip(_og(resp.text), " | MercadoLivre", " | MercadoLibre")
            if title and title.lower() != h.lower():
                return ModuleResult(findings=[Finding(
                    kind="account", source="mercadolibre_intel",
                    title=f"MercadoLibre: {title}",
                    url=url,
                    snippet=f"MercadoLibre seller profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "mercadolibre",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"mercadolibre_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 2. Rappi
# ---------------------------------------------------------------------------
async def rappi_intel(client: Client, seed: str) -> ModuleResult:
    """Rappi store/seller profile (Colombia/LATAM delivery)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="rappi_intel: no handle")
    url = f"https://www.rappi.com.co/tiendas/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="rappi_intel",
                    title=f"Rappi: {title}",
                    url=url,
                    snippet=f"Rappi store profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "rappi",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"rappi_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 3. Cornershop
# ---------------------------------------------------------------------------
async def cornershop_intel(client: Client, seed: str) -> ModuleResult:
    """Cornershop shopper/worker profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="cornershop_intel: no handle")
    url = f"https://cornershopapp.com/en-US/shopper/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="cornershop_intel",
                    title=f"Cornershop: {title}",
                    url=url,
                    snippet=f"Cornershop shopper profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "cornershop",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"cornershop_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 4. OLX
# ---------------------------------------------------------------------------
async def olx_intel(client: Client, seed: str) -> ModuleResult:
    """OLX classifieds seller profile (Brazil/Poland/India)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="olx_intel: no handle")
    url = f"https://www.olx.com.br/perfil/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="olx_intel",
                    title=f"OLX: {title}",
                    url=url,
                    snippet=f"OLX seller profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "olx",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"olx_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 5. Enjoei
# ---------------------------------------------------------------------------
async def enjoei_intel(client: Client, seed: str) -> ModuleResult:
    """Enjoei Brazilian fashion marketplace seller profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="enjoei_intel: no handle")
    url = f"https://www.enjoei.com.br/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="enjoei_intel",
                    title=f"Enjoei: {title}",
                    url=url,
                    snippet=f"Enjoei seller profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "enjoei",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"enjoei_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 6. Elo7
# ---------------------------------------------------------------------------
async def elo7_intel(client: Client, seed: str) -> ModuleResult:
    """Elo7 Brazilian handmade marketplace seller profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="elo7_intel: no handle")
    url = f"https://www.elo7.com.br/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="elo7_intel",
                    title=f"Elo7: {title}",
                    url=url,
                    snippet=f"Elo7 handmade marketplace profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "elo7",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"elo7_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 7. Ciao
# ---------------------------------------------------------------------------
async def ciao_intel(client: Client, seed: str) -> ModuleResult:
    """Ciao Spanish/Italian consumer review site profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="ciao_intel: no handle")
    url = f"https://www.ciao.es/member/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="ciao_intel",
                    title=f"Ciao: {title}",
                    url=url,
                    snippet=f"Ciao reviewer profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "ciao",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"ciao_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 8. Taringa!
# ---------------------------------------------------------------------------
async def taringa_intel(client: Client, seed: str) -> ModuleResult:
    """Taringa! Spanish-language social network profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="taringa_intel: no handle")
    url = f"https://www.taringa.net/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="taringa_intel",
                    title=f"Taringa: {title}",
                    url=url,
                    snippet=f"Taringa social profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "taringa",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"taringa_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 9. Letras.com
# ---------------------------------------------------------------------------
async def letras_intel(client: Client, seed: str) -> ModuleResult:
    """Letras.com music/lyrics platform profile (Brazil)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="letras_intel: no handle")
    url = f"https://www.letras.com/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="letras_intel",
                    title=f"Letras.com: {title}",
                    url=url,
                    snippet=f"Letras.com music profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "letras",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"letras_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 10. iFunny
# ---------------------------------------------------------------------------
async def ifunny_intel(client: Client, seed: str) -> ModuleResult:
    """iFunny meme community user profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="ifunny_intel: no handle")
    url = f"https://ifunny.co/user/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="ifunny_intel",
                    title=f"iFunny: {title}",
                    url=url,
                    snippet=f"iFunny meme community profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "ifunny",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"ifunny_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 11. Amino Apps
# ---------------------------------------------------------------------------
async def amino_intel(client: Client, seed: str) -> ModuleResult:
    """Amino Apps community platform user profile."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="amino_intel: no handle")
    url = f"https://aminoapps.com/u/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="amino_intel",
                    title=f"Amino: {title}",
                    url=url,
                    snippet=f"Amino community profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "amino",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"amino_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 12. Wattpad
# ---------------------------------------------------------------------------
async def wattpad_intel(client: Client, seed: str) -> ModuleResult:
    """Wattpad stories platform user profile (global, strong in LATAM/Philippines)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="wattpad_intel: no handle")
    url = f"https://www.wattpad.com/user/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _og(resp.text)
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="wattpad_intel",
                    title=f"Wattpad: {title}",
                    url=url,
                    snippet=f"Wattpad stories profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "wattpad",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"wattpad_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 13. DeviantArt
# ---------------------------------------------------------------------------
async def deviantart_intel(client: Client, seed: str) -> ModuleResult:
    """DeviantArt artist/creator profile (popular in LATAM)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="deviantart_intel: no handle")
    url = f"https://www.deviantart.com/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _strip(_og(resp.text), "| DeviantArt", "| deviantART")
            if title:
                return ModuleResult(findings=[Finding(
                    kind="account", source="deviantart_intel",
                    title=f"DeviantArt: {title}",
                    url=url,
                    snippet=f"DeviantArt artist profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "deviantart",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"deviantart_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 14. Twitter/X via Nitter mirror
# ---------------------------------------------------------------------------
async def twitter_latam_intel(client: Client, seed: str) -> ModuleResult:
    """Twitter/X handle check via Nitter mirror (keyless, no API required)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="twitter_latam_intel: no handle")
    url = f"https://nitter.net/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _strip(_og(resp.text), " / Nitter")
            if title and title.lower() not in (h.lower(), "nitter"):
                return ModuleResult(findings=[Finding(
                    kind="account", source="twitter_latam_intel",
                    title=f"Twitter/X: {title}",
                    url=f"https://twitter.com/{h}",
                    snippet=f"Twitter/X handle @{h}: display name {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "twitter",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"twitter_latam_intel: no data for {h}")


# ---------------------------------------------------------------------------
# 15. LinkedIn
# ---------------------------------------------------------------------------
async def linkedin_latam_intel(client: Client, seed: str) -> ModuleResult:
    """LinkedIn profile check (og:title approach, no API key required)."""
    h = _h(seed)
    if not h:
        return ModuleResult(skipped="linkedin_latam_intel: no handle")
    url = f"https://www.linkedin.com/in/{h}"
    try:
        resp = await client.get(url, headers=_UA)
        if resp.status_code == 200:
            title = _strip(_og(resp.text), "| LinkedIn", "- LinkedIn")
            if title and title.lower() not in (h.lower(), "linkedin"):
                return ModuleResult(findings=[Finding(
                    kind="account", source="linkedin_latam_intel",
                    title=f"LinkedIn: {title}",
                    url=url,
                    snippet=f"LinkedIn profile: {title}",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "linkedin",
                          "value": h, "display_name": title},
                )])
    except Exception:
        pass
    return ModuleResult(error=f"linkedin_latam_intel: no data for {h}")
