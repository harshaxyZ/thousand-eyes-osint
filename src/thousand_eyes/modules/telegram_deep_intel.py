"""Telegram deep intelligence — channels, bots, and profile scraping.

Telegram has 800M+ users and many public channels/groups.
Public Telegram info is accessible via t.me links.

Sources:
  1. Telegram profile (keyless!):
     GET https://t.me/{handle}
     og:title: "{Full Name}" (sometimes!) or "@{handle}"
     og:description: "{bio}" sometimes
     og:image: profile picture URL

     Hidden: JavaScript contains JSON with user data
     Look for: "tgme_page_title" span

  2. Telegram channel info (keyless!):
     GET https://t.me/s/{channel_handle}
     Returns: HTML feed with:
     - tgme_channel_info: channel name, description, member count
     - subscriber count!

  3. Telegram Bot API (keyless! for public bots):
     GET https://api.telegram.org/bot{TOKEN}/getMe
     But TOKEN is private

     However, we can check if a handle is a bot:
     GET https://t.me/{handle} → title includes "Bot" in page

  4. TGStat (Telegram analytics — keyless!):
     GET https://tgstat.ru/channel/@{handle}
     Returns: og:title, subscriber count, post frequency

  5. Telegram search engines:
     GET https://tlgrm.eu/channels/search/{handle}
     Returns: Telegram channel search results

  6. TelegramDB (not publicly accessible)

  7. Telemetr.io (Telegram analytics — keyless!):
     GET https://telemetr.io/@{handle}
     og: profile data

STRATEGY: Telegram profile (name + bio!), t.me/s/ channel stats (subscriber count!), TGStat
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def telegram_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Telegram deep intel: profile (name + bio!), channel subscriber count!, TGStat analytics."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="telegram_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. Telegram profile page (keyless!)
    try:
        tg_resp = await client.get(
            "https://t.me/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tg_resp.status_code == 200:
            html = tg_resp.text
            # Telegram profile has tgme_page_title span
            title_span_m = re.search(r'<div[^>]+class="tgme_page_title"[^>]*>([^<]+)</div>', html, re.IGNORECASE)
            # Also check og:title
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)

            tg_name = (title_span_m.group(1).strip() if title_span_m else
                       (og_title_m.group(1).strip() if og_title_m else ""))
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Check for channel vs user vs bot
            is_bot = "bot" in html.lower() and "Bot" in (tg_name or "")
            members_m = re.search(r'(\d[\d\s,]+)\s*(?:subscribers|members)', html, re.IGNORECASE)
            members = members_m.group(1).replace(" ", "").replace(",", "") if members_m else ""

            if tg_name and tg_name != "@" + handle:
                entity_type = "bot" if is_bot else ("channel" if members else "user")
                findings.append(Finding(
                    kind="signal" if entity_type in ("channel", "bot") else "identity",
                    source="telegram_deep_intel",
                    title="Telegram " + entity_type + ": @" + handle
                          + " → " + tg_name
                          + (" (" + members + " subs)" if members else ""),
                    url="https://t.me/" + handle,
                    snippet="Telegram: handle=" + handle
                            + " name=" + tg_name
                            + (" type=" + entity_type)
                            + (" subscribers=" + members if members else "")
                            + (" bio=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=1 if entity_type == "user" else 2,
                    data={"class": "identity" if entity_type == "user" else "account",
                          "platform": "telegram",
                          "value": handle,
                          "entity_type": entity_type,
                          "real_name": tg_name if entity_type == "user" else ""},
                ))
    except Exception:
        pass

    # 2. Telegram channel feed (/s/ endpoint — subscriber count!)
    try:
        tg_s_resp = await client.get(
            "https://t.me/s/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tg_s_resp.status_code == 200:
            html2 = tg_s_resp.text
            # Look for channel info
            ch_title_m = re.search(r'<div[^>]+class="tgme_channel_info_header_title[^"]*"[^>]*>.*?<span>([^<]+)</span>', html2, re.IGNORECASE | re.DOTALL)
            members_m2 = re.search(r'(\d[\d\s,]+)\s*(?:subscribers|members)', html2, re.IGNORECASE)
            desc_m2 = re.search(r'<div[^>]+class="tgme_channel_info_description[^"]*"[^>]*>(.*?)</div>', html2, re.IGNORECASE | re.DOTALL)

            ch_name = ch_title_m.group(1).strip() if ch_title_m else ""
            members2 = members_m2.group(1).replace(" ", "").replace(",", "") if members_m2 else ""
            ch_desc = re.sub(r'<[^>]+>', '', desc_m2.group(1)).strip()[:60] if desc_m2 else ""

            if members2 and not any(f.url == "https://t.me/" + handle for f in findings):
                findings.append(Finding(
                    kind="signal", source="telegram_deep_intel",
                    title="Telegram channel: @" + handle
                          + (" → " + ch_name if ch_name else "")
                          + " (" + members2 + " subscribers)",
                    url="https://t.me/" + handle,
                    snippet="Telegram channel: handle=" + handle
                            + (" name=" + ch_name if ch_name else "")
                            + " subscribers=" + members2
                            + (" desc=" + ch_desc if ch_desc else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "telegram",
                          "value": handle,
                          "subscribers": members2},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="telegram_deep_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
