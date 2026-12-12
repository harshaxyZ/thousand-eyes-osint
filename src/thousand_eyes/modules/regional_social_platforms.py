"""Regional and country-specific social platforms.

Covers major platforms dominant in specific regions — Asia, Eastern Europe,
Latin America, Middle East, etc.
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
        html, re.I
    )
    return (m.group(1) or m.group(2) or "").strip() if m else ""


def _strip(title: str, *suffixes) -> str:
    for suf in suffixes:
        title = re.sub(re.escape(suf) + r"$", "", title, flags=re.I).strip()
    return title


async def vk_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """VKontakte (VK) Russian social network profile."""
        h = _h(seed)
        url = f"https://vk.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # VK shows og:title for public profiles
        title = _strip(_og(r.text), " | VK", " | ВКонтакте")
        if not title or title.lower() in ("vk", "vkontakte", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vk_intel",
            title=f"VK: {h}",
            url=url,
            snippet=f"VKontakte profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vk", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def ok_ru_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Odnoklassniki (ok.ru) profile lookup."""
        h = _h(seed)
        url = f"https://ok.ru/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | Одноклассники", " | OK.RU")
        if not title or title.lower() in ("одноклассники", "ok.ru", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ok_ru_intel",
            title=f"OK.ru: {h}",
            url=url,
            snippet=f"Odnoklassniki social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "ok_ru", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def weibo_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Weibo Chinese microblogging profile."""
        h = _h(seed)
        url = f"https://weibo.com/n/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " 的微博", " 的个人主页", " - 微博")
        if not title or title.lower() in ("weibo", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="weibo_intel",
            title=f"Weibo: {h}",
            url=url,
            snippet=f"Weibo microblog profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "weibo", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def xing_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """XING German professional network profile."""
        h = _h(seed)
        url = f"https://www.xing.com/profile/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | XING", " - XING")
        if not title or title.lower() in ("xing", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="xing_intel",
            title=f"XING: {h}",
            url=url,
            snippet=f"XING professional profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "xing", "value": h,
                  "url": url, "display_name": title,
                  "real_name": title if " " in title else ""},
        )])
    except Exception:
        return ModuleResult()

async def taringa_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Taringa! Latin American social network."""
        h = _h(seed)
        url = f"https://www.taringa.net/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " en Taringa!", " | Taringa!")
        if not title or title.lower() in ("taringa", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="taringa_intel",
            title=f"Taringa: {h}",
            url=url,
            snippet=f"Taringa! social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "taringa", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def mix_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Mix.com content discovery profile."""
        h = _h(seed)
        url = f"https://mix.com/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Mix", " | Mix")
        if not title or title.lower() in ("mix", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mix_intel",
            title=f"Mix: {h}",
            url=url,
            snippet=f"Mix.com content profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mix", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def flipboard_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Flipboard news magazine profile."""
        h = _h(seed)
        url = f"https://flipboard.com/@{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " on Flipboard", " | Flipboard")
        if not title or title.lower() in ("flipboard", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="flipboard_intel",
            title=f"Flipboard: {h}",
            url=url,
            snippet=f"Flipboard news magazine profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "flipboard", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

async def diaspora_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Diaspora federated social network profile (Diaspora Foundation pod)."""
        h = _h(seed)
        url = f"https://diaspora.social/people/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), " | diaspora*", " - diaspora*")
        if not title or title.lower() in ("diaspora", ""):
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="diaspora_intel",
            title=f"Diaspora: {h}",
            url=url,
            snippet=f"Diaspora federated social profile: {title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "diaspora", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()

