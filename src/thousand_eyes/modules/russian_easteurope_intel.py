"""Russian and Eastern European digital platform intelligence arms."""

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


async def vk_intel(client: Client, seed: str) -> ModuleResult:
    """VK.com profile lookup."""
    h = _h(seed)
    url = f"https://vk.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _strip(_og(r.text), " | ВКонтакте", " | VK")
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vk_intel",
            title=f"VK: {og}",
            url=url, snippet=f"VK profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "vk", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def ok_ru_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Odnoklassniki deep profile lookup."""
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
            kind="account", source="ok_ru_deep_intel",
            title=f"Odnoklassniki: {og}",
            url=url, snippet=f"Odnoklassniki profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "ok_ru", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def mail_ru_intel(client: Client, seed: str) -> ModuleResult:
    """Mail.ru social profile lookup."""
    h = _h(seed)
    url = f"https://my.mail.ru/mail/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mail_ru_intel",
            title=f"Mail.ru: {og}",
            url=url, snippet=f"Mail.ru social profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "mail_ru", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def yandex_zen_intel(client: Client, seed: str) -> ModuleResult:
    """Yandex Zen blog lookup."""
    h = _h(seed)
    url = f"https://zen.yandex.ru/id/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="yandex_zen_intel",
            title=f"Yandex Zen: {og}",
            url=url, snippet=f"Yandex Zen blog: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "yandex_zen", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def habr_intel(client: Client, seed: str) -> ModuleResult:
    """Habr.com Russian tech blog lookup."""
    h = _h(seed)
    url = f"https://habr.com/en/users/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="habr_intel",
            title=f"Habr: {og}",
            url=url, snippet=f"Habr.com tech blog profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "habr", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def pikabu_intel(client: Client, seed: str) -> ModuleResult:
    """Pikabu.ru Russian Reddit-style community lookup."""
    h = _h(seed)
    url = f"https://pikabu.ru/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="pikabu_intel",
            title=f"Pikabu: {og}",
            url=url, snippet=f"Pikabu.ru profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "pikabu", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def dtf_intel(client: Client, seed: str) -> ModuleResult:
    """DTF.ru gaming and tech community lookup."""
    h = _h(seed)
    url = f"https://dtf.ru/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dtf_intel",
            title=f"DTF.ru: {og}",
            url=url, snippet=f"DTF.ru gaming/tech profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "dtf_ru", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def vc_ru_intel(client: Client, seed: str) -> ModuleResult:
    """VC.ru Russian startup community lookup."""
    h = _h(seed)
    url = f"https://vc.ru/u/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="vc_ru_intel",
            title=f"VC.ru: {og}",
            url=url, snippet=f"VC.ru startup community profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "vc_ru", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def spark_ru_intel(client: Client, seed: str) -> ModuleResult:
    """Spark.ru Russian startup network lookup."""
    h = _h(seed)
    url = f"https://spark.ru/user/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="spark_ru_intel",
            title=f"Spark.ru: {og}",
            url=url, snippet=f"Spark.ru startup network profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "spark_ru", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def freelancehunt_intel(client: Client, seed: str) -> ModuleResult:
    """FreelanceHunt.com Ukrainian freelance platform lookup."""
    h = _h(seed)
    url = f"https://freelancehunt.com/freelancer/{h}.html"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="freelancehunt_intel",
            title=f"FreelanceHunt: {og}",
            url=url, snippet=f"FreelanceHunt freelancer profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "freelancehunt", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def work_ua_intel(client: Client, seed: str) -> ModuleResult:
    """Work.ua Ukrainian job platform lookup."""
    h = _h(seed)
    url = f"https://www.work.ua/resumes/?q={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="work_ua_intel",
            title=f"Work.ua: {og}",
            url=url, snippet=f"Work.ua job platform search: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "work_ua", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def dou_ua_intel(client: Client, seed: str) -> ModuleResult:
    """DOU.ua Ukrainian IT community lookup."""
    h = _h(seed)
    url = f"https://dou.ua/users/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="dou_ua_intel",
            title=f"DOU.ua: {og}",
            url=url, snippet=f"DOU.ua Ukrainian IT community profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "dou_ua", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def djinni_intel(client: Client, seed: str) -> ModuleResult:
    """Djinni.co Ukrainian tech jobs platform lookup."""
    h = _h(seed)
    url = f"https://djinni.co/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="djinni_intel",
            title=f"Djinni: {og}",
            url=url, snippet=f"Djinni.co tech jobs profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "djinni", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def robota_ua_intel(client: Client, seed: str) -> ModuleResult:
    """Robota.ua Ukrainian jobs platform lookup."""
    h = _h(seed)
    url = f"https://robota.ua/candidates/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        og = _og(r.text)
        if not og:
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="robota_ua_intel",
            title=f"Robota.ua: {og}",
            url=url, snippet=f"Robota.ua jobs profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "robota_ua", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()


async def telegram_intel(client: Client, seed: str) -> ModuleResult:
    """Telegram public profile/channel preview lookup."""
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
            kind="account", source="telegram_intel",
            title=f"Telegram: {og}",
            url=url, snippet=f"Telegram public profile: {og}",
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "telegram", "value": h,
                  "url": url, "display_name": og},
        )])
    except Exception:
        return ModuleResult()
