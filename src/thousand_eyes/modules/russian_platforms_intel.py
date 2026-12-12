"""Russian and Eastern European platform intelligence — 15 arms.

Covers VKontakte, Odnoklassniki, Telegram public channels (with subscriber
count extraction), Habr.com, Pikabu, LiveJournal, Mail.ru, Avito, hh.ru,
SuperJob, and other CIS-region platforms.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}


def _h(seed: str) -> str:
    return seed.split("@")[0].lower().lstrip("@") if "@" in seed else seed.lower().lstrip("@")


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
# 1. vk_deep_intel — VKontakte deep profile
# ---------------------------------------------------------------------------
async def vk_deep_intel(client: Client, seed: str) -> ModuleResult:
    """VKontakte (VK) deep profile: og:title for real name + location."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://vk.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| VK", "| ВКонтакте", "ВКонтакте", "VK")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        # Extract friends/followers from page if visible
        followers_m = re.search(r'(\d[\d\s,]*)\s*(?:friends?|друзей|подписчик)', r.text, re.I)
        followers = followers_m.group(1).strip() if followers_m else ""
        snippet = f"VK: handle={h} name={title}"
        if followers:
            snippet += f" followers={followers}"
        return ModuleResult(findings=[Finding(
            kind="account", source="vk_deep_intel",
            title=f"VK: @{h} ({title})",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "vk", "value": h,
                  "url": url, "display_name": title,
                  **({"followers": followers} if followers else {})},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 2. ok_ru_deep_intel — Odnoklassniki
# ---------------------------------------------------------------------------
async def ok_ru_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Odnoklassniki (OK.ru) social network profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://ok.ru/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| OK", "| Одноклассники", "Одноклассники", "OK.ru")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="ok_ru_deep_intel",
            title=f"Odnoklassniki: @{h} ({title})",
            url=url,
            snippet=f"OK.ru: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "odnoklassniki", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 3. telegram_public_intel — Telegram public channel with subscriber count
# ---------------------------------------------------------------------------
async def telegram_public_intel(client: Client, seed: str) -> ModuleResult:
    """Telegram public channel/username: extracts subscriber count from og:description."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://t.me/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        # Extract og:title for display name
        title_m = re.search(
            r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
            r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
            r.text, re.I,
        )
        display = ""
        if title_m:
            display = (title_m.group(1) or title_m.group(2) or "").strip()
            display = re.sub(r"\s+-\s+Telegram$", "", display, flags=re.I).strip()
        if not display:
            return ModuleResult()
        # Extract subscriber/member count from page text
        subs_m = re.search(r'([\d\s,]+)\s+(?:members?|subscribers?|followers?)', r.text, re.I)
        snippet = f"Telegram: @{h} ({display})"
        if subs_m:
            snippet += f" — {subs_m.group(1).strip()} subscribers"
        return ModuleResult(findings=[Finding(
            kind="account", source="telegram_public_intel",
            title=f"Telegram: @{h}",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "telegram_public", "value": h,
                  "url": url, "display_name": display,
                  **({"subscribers": subs_m.group(1).strip()} if subs_m else {})},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 4. yandex_map_intel — Yandex Maps contributions
# ---------------------------------------------------------------------------
async def yandex_map_intel(client: Client, seed: str) -> ModuleResult:
    """Yandex Maps user contributions profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://maps.yandex.ru/users/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Яндекс Карты", "Яндекс Карты", "Yandex Maps")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="yandex_map_intel",
            title=f"Yandex Maps: {h} ({title})",
            url=url,
            snippet=f"Yandex Maps contributor: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "yandex_maps", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 5. habr_intel — Habr.com tech blog (JSON API)
# ---------------------------------------------------------------------------
async def habr_intel(client: Client, seed: str) -> ModuleResult:
    """Habr.com Russian tech blogging community (JSON API, keyless)."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    api_url = f"https://habr.com/api/v2/users/{h}/"
    profile_url = f"https://habr.com/en/users/{h}/"
    try:
        r = await client.get(api_url, headers=_UA)
        if r.status_code != 200:
            return ModuleResult()
        data = r.json() if r.text else {}
        alias = data.get("alias") or h
        full_name = data.get("fullname") or ""
        karma = data.get("karma") or 0
        rating = data.get("rating") or 0
        if not alias and not full_name:
            return ModuleResult()
        display = full_name or alias
        snippet = f"Habr.com tech: alias={alias}"
        if full_name:
            snippet += f" fullname={full_name}"
        if karma:
            snippet += f" karma={karma}"
        return ModuleResult(findings=[Finding(
            kind="account", source="habr_intel",
            title=f"Habr: @{alias} ({display})",
            url=profile_url,
            snippet=snippet,
            evidence="api_check", tier=1,
            data={"class": "account", "platform": "habr", "value": alias,
                  "url": profile_url, "display_name": display,
                  "karma": karma, "rating": rating},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 6. pikabu_intel — Pikabu.ru
# ---------------------------------------------------------------------------
async def pikabu_intel(client: Client, seed: str) -> ModuleResult:
    """Pikabu.ru Russian social news/meme community profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://pikabu.ru/@{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Пикабу", "Пикабу", "Pikabu")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="pikabu_intel",
            title=f"Pikabu: @{h} ({title})",
            url=url,
            snippet=f"Pikabu Russian community: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "pikabu", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 7. livejournal_intel — LiveJournal
# ---------------------------------------------------------------------------
async def livejournal_intel(client: Client, seed: str) -> ModuleResult:
    """LiveJournal blog profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.livejournal.com/userinfo.bml?user={h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| LiveJournal", "LiveJournal")
        # Also try to find username in page
        name_m = re.search(r'<b class="username">([^<]+)</b>', r.text, re.I)
        name = name_m.group(1).strip() if name_m else title
        if not name or name.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="livejournal_intel",
            title=f"LiveJournal: @{h} ({name})",
            url=url,
            snippet=f"LiveJournal blog: handle={h} display={name}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "livejournal", "value": h,
                  "url": url, "display_name": name},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 8. myspace_russia_intel — MySpace (global but used in Russia)
# ---------------------------------------------------------------------------
async def myspace_russia_intel(client: Client, seed: str) -> ModuleResult:
    """MySpace profile presence check (global legacy network)."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://myspace.com/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Myspace", "Myspace")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="myspace_russia_intel",
            title=f"MySpace: @{h} ({title})",
            url=url,
            snippet=f"MySpace legacy: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "myspace", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 9. mail_ru_intel — Mail.ru social (My World)
# ---------------------------------------------------------------------------
async def mail_ru_intel(client: Client, seed: str) -> ModuleResult:
    """Mail.ru My World social network profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://my.mail.ru/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Мой Мир", "Мой Мир@Mail.Ru", "Mail.ru")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="mail_ru_intel",
            title=f"Mail.ru: @{h} ({title})",
            url=url,
            snippet=f"Mail.ru My World: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "mail_ru", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 10. zveronline_intel — Russian animal classifieds
# ---------------------------------------------------------------------------
async def zveronline_intel(client: Client, seed: str) -> ModuleResult:
    """ZverOnline Russian animal classifieds user profile."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://zveronline.ru/users/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| ZverOnline", "ZverOnline")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="zveronline_intel",
            title=f"ZverOnline: @{h} ({title})",
            url=url,
            snippet=f"Russian animal classifieds: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "zveronline", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 11. avito_intel — Avito classifieds Russia
# ---------------------------------------------------------------------------
async def avito_intel(client: Client, seed: str) -> ModuleResult:
    """Avito Russian classifieds seller profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.avito.ru/{h}/profile"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| Авито", "Авито", "Avito")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="account", source="avito_intel",
            title=f"Avito: @{h} ({title})",
            url=url,
            snippet=f"Avito classifieds: handle={h} display={title}",
            evidence="profile_page", tier=1,
            data={"class": "account", "platform": "avito", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 12. cian_intel — CIAN real estate Russia
# ---------------------------------------------------------------------------
async def cian_intel(client: Client, seed: str) -> ModuleResult:
    """CIAN Russian real estate platform agent profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.cian.ru/agents/{h}/"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| ЦИАН", "ЦИАН", "CIAN")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="identity", source="cian_intel",
            title=f"CIAN: {h} ({title})",
            url=url,
            snippet=f"CIAN real estate: handle={h} name={title}",
            evidence="profile_page", tier=1,
            data={"class": "identity", "platform": "cian", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 13. hh_ru_intel — HeadHunter Russia job profile
# ---------------------------------------------------------------------------
async def hh_ru_intel(client: Client, seed: str) -> ModuleResult:
    """HeadHunter (hh.ru) Russian job portal applicant profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://hh.ru/applicant/resumes/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "— Вакансии", "hh.ru", "HeadHunter")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="identity", source="hh_ru_intel",
            title=f"HH.ru: {h} ({title})",
            url=url,
            snippet=f"HeadHunter Russia job: handle={h} name={title}",
            evidence="profile_page", tier=1,
            data={"class": "identity", "platform": "hh_ru", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 14. superjob_intel — SuperJob Russia
# ---------------------------------------------------------------------------
async def superjob_intel(client: Client, seed: str) -> ModuleResult:
    """SuperJob Russian job marketplace profile check."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.superjob.ru/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| SuperJob", "SuperJob", "Superjob.ru")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        return ModuleResult(findings=[Finding(
            kind="identity", source="superjob_intel",
            title=f"SuperJob: {h} ({title})",
            url=url,
            snippet=f"SuperJob Russia job: handle={h} name={title}",
            evidence="profile_page", tier=1,
            data={"class": "identity", "platform": "superjob", "value": h,
                  "url": url, "display_name": title},
        )])
    except Exception:
        return ModuleResult()


# ---------------------------------------------------------------------------
# 15. linkedin_russia_intel — LinkedIn in Russian market
# ---------------------------------------------------------------------------
async def linkedin_russia_intel(client: Client, seed: str) -> ModuleResult:
    """LinkedIn profile check with Russian/CIS market context."""
    h = _h(seed)
    if not h:
        return ModuleResult()
    url = f"https://www.linkedin.com/in/{h}"
    try:
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500:
            return ModuleResult()
        title = _strip(_og(r.text), "| LinkedIn", "- LinkedIn", "LinkedIn")
        if not title or title.lower() == h.lower():
            return ModuleResult()
        # Check for Cyrillic characters as a Russian market signal
        has_ru = bool(re.search(r'[Ѐ-ӿ]', title))
        snippet = f"LinkedIn (RU market): handle={h} name={title}"
        if has_ru:
            snippet += " [Cyrillic name detected]"
        return ModuleResult(findings=[Finding(
            kind="identity", source="linkedin_russia_intel",
            title=f"LinkedIn: {h} ({title})",
            url=url,
            snippet=snippet,
            evidence="profile_page", tier=1,
            data={"class": "identity", "platform": "linkedin_ru", "value": h,
                  "url": url, "display_name": title, "has_cyrillic": has_ru},
        )])
    except Exception:
        return ModuleResult()
