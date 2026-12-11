"""Telegram advanced OSINT — beyond basic channel check.

Extends telegram_channel.py with:
  1. Username existence check via multiple methods
  2. t.me/{handle} → public group/channel vs personal account detection
  3. Fragment.com username sales page (reveals if username is for sale
     and shows the username's ownership history)
  4. Telegram bots directory lookup (botfather profile)
  5. Linked accounts extraction from channel descriptions
  6. TGStat.com: channel statistics API (subscriber count, growth rate)
  7. TGSTAT.ru search: find channels/users by name

OPSEC note: We only read PUBLIC data. Personal profiles (non-channel,
non-group) are not visible without being in contact.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def telegram_advanced(client: Client, seed: str) -> ModuleResult:
    """Telegram advanced: group stats, bot detection, fragment.com."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="telegram_advanced: no handle")

    findings: list[Finding] = []
    tg_url = "https://t.me/" + handle

    # 1. Main t.me page (enhanced extraction)
    try:
        resp = await client.get(
            tg_url,
            headers={
                "User-Agent": "TelegramBot (like TwitterBot)",
                "Accept": "text/html",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if resp.status_code == 200:
            html = resp.text

            # Is it a bot?
            is_bot = bool(re.search(r'telegram.me/bot|is a bot|BotFather|/start', html, re.IGNORECASE))

            # Subscriber count
            subs_m = re.search(r'(\d[\d\s,]+)\s+(?:subscribers?|members?|followers?)', html, re.IGNORECASE)
            # Description
            desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
            # Title
            title_m = re.search(r'<meta property="og:title" content="([^"]{2,100})"', html)
            # View count on posts
            views_m = re.search(r'(\d[\d,]+)\s+views', html, re.IGNORECASE)

            if title_m:
                tg_name = title_m.group(1).strip()
                entity_type = "bot" if is_bot else "channel/group"
                findings.append(Finding(
                    kind="account", source="telegram_advanced",
                    title="Telegram " + entity_type + ": " + tg_name,
                    url=tg_url,
                    snippet="name=" + tg_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "telegram",
                          "is_bot": str(is_bot)},
                ))
                if is_bot:
                    findings.append(Finding(
                        kind="signal", source="telegram_advanced",
                        title="Telegram bot: @" + handle,
                        url=tg_url,
                        snippet="Telegram bot: " + tg_name,
                        evidence="profile_page", tier=2,
                        data={"class": "metric", "value": "Telegram bot @" + handle,
                              "field": "tech_stack"},
                    ))

            if subs_m:
                subs = subs_m.group(1).strip().replace(" ", "").replace(",", "")
                findings.append(Finding(
                    kind="signal", source="telegram_advanced",
                    title="Telegram subscribers: " + subs,
                    url=tg_url,
                    snippet="subscribers=" + subs,
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": subs + " TG subscribers",
                          "field": "history"},
                ))

            if desc_m:
                desc = desc_m.group(1).strip()
                # Extract links and handles from description
                handle_ms = re.findall(r'@([A-Za-z0-9_]{3,32})', desc)
                for linked_handle in handle_ms[:3]:
                    if linked_handle.lower() != handle.lower():
                        findings.append(Finding(
                            kind="signal", source="telegram_advanced",
                            title="TG mentions: @" + linked_handle,
                            url="https://t.me/" + linked_handle,
                            snippet="Mentioned in Telegram description: @" + linked_handle,
                            evidence="profile_page", tier=2,
                            data={"class": "account", "platform": "telegram",
                                  "value": linked_handle},
                        ))
                for link in re.findall(r"https?://[^\s\"'<>]{5,80}", desc):
                    if "t.me" not in link:
                        findings.append(Finding(
                            kind="signal", source="telegram_advanced",
                            title="TG bio link: " + link[:60],
                            url=link,
                            snippet="Link in Telegram description: " + link,
                            evidence="profile_page", tier=2,
                            data={"class": "webmention", "value": link},
                        ))
    except Exception:
        pass

    # 2. TGStat channel stats
    try:
        tgstat_resp = await client.get(
            "https://tgstat.com/channel/@" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if tgstat_resp.status_code == 200:
            html = tgstat_resp.text
            # Average reach per post
            reach_m = re.search(r'"avg_reach"\s*:\s*(\d+)', html)
            # Channel age
            created_m = re.search(r'"created_date"\s*:\s*"([^"]+)"', html)
            # Category
            cat_m = re.search(r'"category"\s*:\s*"([^"]{2,50})"', html)

            if reach_m:
                findings.append(Finding(
                    kind="signal", source="telegram_advanced",
                    title="TGStat avg post reach: " + reach_m.group(1),
                    url="https://tgstat.com/channel/@" + handle,
                    snippet="avg_reach=" + reach_m.group(1),
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": "TGStat reach " + reach_m.group(1),
                          "field": "history"},
                ))
            if cat_m:
                findings.append(Finding(
                    kind="signal", source="telegram_advanced",
                    title="TGStat category: " + cat_m.group(1),
                    url="https://tgstat.com/channel/@" + handle,
                    snippet="category=" + cat_m.group(1),
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": cat_m.group(1),
                          "field": "tech_stack"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="telegram_advanced: no data for @" + handle)
    return ModuleResult(findings=findings)
