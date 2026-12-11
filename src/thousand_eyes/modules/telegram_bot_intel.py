"""Telegram bot intelligence — detecting if a handle is a bot, analyzing bot data.

Telegram bots have public information accessible via:
  1. Bot detection:
     GET https://t.me/{handle}bot  (or just {handle})
     If it's a bot, t.me shows "BOT" badge

  2. BotInfo API (keyless):
     GET https://t.me/botsarchive/{handle}bot (Telegram Bots Archive)
     Shows: bot name, description, commands

  3. BOTList:
     GET https://botlist.me/bots/{handle}
     Returns: bot description, category, commands, screenshots

  4. StoreBot:
     GET https://storebot.me/bot/{handle}
     Returns: bot info, language, reviews

  5. BotCatalog:
     GET https://www.botcatalog.org/bots/{handle}

  6. BotMaster:
     GET https://botsfortelegram.com/bot/{handle}

  7. Creator identification:
     Some bots expose /help or /start → description includes creator info
     Example: "Created by @username" or "Built by name@email.com"

  8. GitHub link in bot description:
     Open source bots frequently link to their GitHub repo
     GET github repo → find actual creator's GitHub handle → pivot!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def telegram_bot_intel(client: Client, seed: str) -> ModuleResult:
    """Telegram bot intelligence: BOTList, StoreBot, creator detection."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="telegram_bot_intel: no handle")

    # Only process if likely a bot (ends in 'bot' or 'Bot')
    if not handle.lower().endswith("bot"):
        # Still try, but less likely to find anything
        bot_handle = handle + "bot"
    else:
        bot_handle = handle

    findings: list[Finding] = []

    # 1. Official T.me page
    try:
        tm_resp = await client.get(
            "https://t.me/" + bot_handle,
            headers={"User-Agent": "TelegramBot"},
            timeout=4.0,
            follow_redirects=True,
        )
        if tm_resp.status_code == 200:
            html = tm_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]+)"', html)

            is_bot = "bot" in html.lower() and ("BOT" in html or "bot account" in html.lower())

            if og_title_m and (is_bot or handle.lower().endswith("bot")):
                bot_name = og_title_m.group(1).strip()
                bot_desc = og_desc_m.group(1).strip() if og_desc_m else ""

                findings.append(Finding(
                    kind="account", source="telegram_bot_intel",
                    title="Telegram bot: " + bot_name,
                    url="https://t.me/" + bot_handle,
                    snippet="Telegram bot: name=" + bot_name + " desc=" + bot_desc[:80],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "telegram_bot"},
                ))

                # Creator info in description
                if bot_desc:
                    creator_m = re.search(r'(?:by|created|built|made)\s+(?:by\s+)?@([a-zA-Z0-9_]+)', bot_desc, re.I)
                    if creator_m:
                        creator_handle = creator_m.group(1)
                        findings.append(Finding(
                            kind="signal", source="telegram_bot_intel",
                            title="Telegram bot creator: @" + creator_handle,
                            url="https://t.me/" + creator_handle,
                            snippet="Bot description: creator=" + creator_handle,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "value": creator_handle},
                            emit_lead={"kind": "handle", "value": creator_handle},
                        ))

                    # Email in description
                    emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', bot_desc)
                    for em in emails[:1]:
                        findings.append(Finding(
                            kind="identity", source="telegram_bot_intel",
                            title="Email in bot description: " + em.lower(),
                            url="https://t.me/" + bot_handle,
                            snippet="Bot description email: " + em.lower(),
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": em.lower()},
                            emit_lead={"kind": "email", "value": em.lower()},
                        ))

                    # GitHub link in description
                    gh_m = re.search(r'github\.com/([a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+)', bot_desc)
                    if gh_m:
                        gh_repo = gh_m.group(1)
                        gh_owner = gh_repo.split("/")[0]
                        findings.append(Finding(
                            kind="signal", source="telegram_bot_intel",
                            title="Bot GitHub: " + gh_repo,
                            url="https://github.com/" + gh_repo,
                            snippet="Bot links to GitHub: " + gh_repo,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": "github", "value": gh_owner},
                            emit_lead={"kind": "handle", "value": gh_owner},
                        ))
    except Exception:
        pass

    # 2. BOTList (directory of Telegram bots)
    try:
        bl_resp = await client.get(
            "https://botlist.me/bots/" + bot_handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if bl_resp.status_code == 200:
            html = bl_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]+)"', html)
            if og_title_m:
                bl_name = og_title_m.group(1).strip()
                if bl_name and "BOTList" not in bl_name:
                    if not any(f.url and "t.me" in f.url for f in findings):
                        findings.append(Finding(
                            kind="account", source="telegram_bot_intel",
                            title="BOTList: " + bl_name,
                            url="https://botlist.me/bots/" + bot_handle,
                            snippet="BOTList entry for Telegram bot: " + bl_name,
                            evidence="profile_page", tier=2,
                            data={"class": "account", "platform": "telegram_bot"},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="telegram_bot_intel: no bot data for: " + handle)
    return ModuleResult(findings=findings)
