"""African and Middle Eastern digital platform intelligence arms."""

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


async def telegram_channel_intel(client: Client, seed: str) -> ModuleResult:
    """Telegram public channel lookup."""
    h = _h(seed)
    url = f"https://t.me/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " – Telegram", " - Telegram")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="telegram_channel_intel",
            title=f"Telegram Channel: {og}",
            url=url, snippet=f"Telegram public channel: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "telegram_channel", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def wechat_intel(client: Client, seed: str) -> ModuleResult:
    """WeChat official account lookup."""
    h = _h(seed)
    url = f"https://weixin.qq.com/r/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="wechat_intel",
            title=f"WeChat: {og}",
            url=url, snippet=f"WeChat official account: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "wechat", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def vk_deep_intel(client: Client, seed: str) -> ModuleResult:
    """VK.com profile deep lookup."""
    h = _h(seed)
    url = f"https://vk.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | VK")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vk_deep_intel",
            title=f"VK: {og}",
            url=url, snippet=f"VK.com profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "vk", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def ok_ru_intel(client: Client, seed: str) -> ModuleResult:
    """OK.ru Russian social network profile lookup."""
    h = _h(seed)
    url = f"https://ok.ru/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ok_ru_intel",
            title=f"OK.ru: {og}",
            url=url, snippet=f"OK.ru Russian social profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "ok_ru", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def nairaland_intel(client: Client, seed: str) -> ModuleResult:
    """Nairaland Nigeria forum profile lookup."""
    h = _h(seed)
    url = f"https://www.nairaland.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="nairaland_intel",
            title=f"Nairaland: {og}",
            url=url, snippet=f"Nairaland Nigeria forum: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "nairaland", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def jiji_intel(client: Client, seed: str) -> ModuleResult:
    """Jiji.ng Nigeria classifieds seller lookup."""
    h = _h(seed)
    url = f"https://jiji.ng/seller/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="jiji_intel",
            title=f"Jiji.ng: {og}",
            url=url, snippet=f"Jiji.ng Nigeria classifieds: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "jiji_ng", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def jumia_intel(client: Client, seed: str) -> ModuleResult:
    """Jumia Africa e-commerce seller lookup."""
    h = _h(seed)
    url = f"https://www.jumia.com.ng/catalog/?q={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="jumia_intel",
            title=f"Jumia: {og}",
            url=url, snippet=f"Jumia Africa e-commerce: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "jumia", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def konga_intel(client: Client, seed: str) -> ModuleResult:
    """Konga Nigeria e-commerce seller lookup."""
    h = _h(seed)
    url = f"https://www.konga.com/catalog/list/?q={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="konga_intel",
            title=f"Konga: {og}",
            url=url, snippet=f"Konga Nigeria e-commerce: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "konga", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def olx_nigeria_intel(client: Client, seed: str) -> ModuleResult:
    """OLX Nigeria classifieds profile lookup."""
    h = _h(seed)
    url = f"https://www.olx.com.ng/profile/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="olx_nigeria_intel",
            title=f"OLX Nigeria: {og}",
            url=url, snippet=f"OLX Nigeria classifieds: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "olx_nigeria", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def bayt_intel(client: Client, seed: str) -> ModuleResult:
    """Bayt.com Middle East job portal profile lookup."""
    h = _h(seed)
    url = f"https://www.bayt.com/en/professionals/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="bayt_intel",
            title=f"Bayt.com: {og}",
            url=url, snippet=f"Bayt.com Middle East jobs: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "bayt", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def naukrigulf_intel(client: Client, seed: str) -> ModuleResult:
    """NaukriGulf UAE/GCC job portal profile lookup."""
    h = _h(seed)
    url = f"https://www.naukrigulf.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="naukrigulf_intel",
            title=f"NaukriGulf: {og}",
            url=url, snippet=f"NaukriGulf UAE/GCC jobs: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "naukrigulf", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def wuzzuf_intel(client: Client, seed: str) -> ModuleResult:
    """Wuzzuf Egypt job portal profile lookup."""
    h = _h(seed)
    url = f"https://wuzzuf.net/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="wuzzuf_intel",
            title=f"Wuzzuf: {og}",
            url=url, snippet=f"Wuzzuf Egypt jobs: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "wuzzuf", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def waseet_intel(client: Client, seed: str) -> ModuleResult:
    """Waseet.com Arab classifieds profile lookup."""
    h = _h(seed)
    url = f"https://www.waseet.net/en/profile/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="waseet_intel",
            title=f"Waseet: {og}",
            url=url, snippet=f"Waseet.com Arab classifieds: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "waseet", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def dubizzle_intel(client: Client, seed: str) -> ModuleResult:
    """Dubizzle UAE classifieds profile lookup."""
    h = _h(seed)
    url = f"https://www.dubizzle.com/profile/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dubizzle_intel",
            title=f"Dubizzle: {og}",
            url=url, snippet=f"Dubizzle UAE classifieds: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "dubizzle", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def souq_intel(client: Client, seed: str) -> ModuleResult:
    """Souq/Amazon.ae seller lookup."""
    h = _h(seed)
    url = f"https://www.amazon.ae/s?me={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="souq_intel",
            title=f"Amazon.ae/Souq: {og}",
            url=url, snippet=f"Souq/Amazon.ae seller: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "souq_amazon_ae", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()
