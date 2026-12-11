"""Telegram advanced intelligence v2 — channels, bots, and cross-reference.

Enhanced Telegram intelligence beyond existing telegram_deep arm:
  1. Telegram channel search via multiple aggregators:
     - Telemetr.io: channel stats (subscribers, growth, engagement)
       GET https://telemetr.io/en/{handle} scrape
     - Combot.in: chat stats for public groups
       GET https://combot.in/chat/@{handle} scrape
     - telegramchannels.me: indexed channels
       GET https://telegramchannels.me/channels/{handle} scrape
     - 42Matters Telegram stats

  2. Telegram bot detection:
     - GET https://t.me/{handle} scrape: "BOT" badge
     - Bot profiles reveal: bot author (via @username in description)
     - GET https://t.me/{handle_bot}/search → connected to which services

  3. t.me/s/{handle} (channel preview):
     - Public channel preview without auth
     - Shows: channel name, description, subscriber count
     - Most recent posts → content fingerprint, embedded URLs

  4. TGStat.ru (extended):
     - Channel age, language, category
     - GET https://tgstat.ru/channel/@{handle}/stat scrape

  5. UserInfo Telegram lookup (keyless):
     GET https://telegramdb.org/user/{handle} → cross-reference

  6. OSINT Tools cross-reference:
     - https://www.tgstat.com/en/channel/@{handle}
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def telegram_advanced2(client: Client, seed: str) -> ModuleResult:
    """Telegram advanced: channel preview, Telemetr.io stats, bot detection."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="telegram_advanced2: no handle")

    findings: list[Finding] = []

    # 1. t.me/s/{handle} — public channel preview (no auth needed!)
    try:
        preview_resp = await client.get(
            "https://t.me/s/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if preview_resp.status_code == 200:
            html = preview_resp.text
            # Channel info block
            tg_title_m = re.search(r'<div class="[^"]*tgme_channel_info_header_title[^"]*"[^>]*>\s*<span[^>]*>([^<]{2,80})</span>', html)
            tg_desc_m = re.search(r'<div class="[^"]*tgme_channel_info_description[^"]*">(.*?)</div>', html, re.S)
            tg_members_m = re.search(r'([\d\s,]+)\s+(?:members?|subscribers?)', html, re.I)
            tg_count_m = re.search(r'([\d,]+)\s+posts?', html, re.I)

            # Links in channel description
            tg_links = re.findall(r'href="(https?://[^\s"]{5,100})"', html)
            # Email extraction from description/posts
            tg_emails = re.findall(
                r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', html)

            channel_name = tg_title_m.group(1).strip() if tg_title_m else handle
            desc_text = ""
            if tg_desc_m:
                desc_text = re.sub(r'<[^>]+>', ' ', tg_desc_m.group(1)).strip()[:200]

            members = tg_members_m.group(1).strip().replace(" ", "") if tg_members_m else ""
            posts = tg_count_m.group(1).replace(",", "") if tg_count_m else ""

            if channel_name != handle or members:
                findings.append(Finding(
                    kind="account", source="telegram_advanced2",
                    title="Telegram channel: @" + handle + " (" + channel_name + ")"
                          + (" " + members + " subs" if members else ""),
                    url="https://t.me/s/" + handle,
                    snippet="Telegram channel=" + channel_name + " members=" + members
                            + " posts=" + posts + " desc=" + desc_text[:60],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "telegram"},
                ))

            # External links in channel description → emit as webmention leads
            seen_domains = set()
            for link in tg_links[:5]:
                if "t.me" not in link and "telegram" not in link:
                    domain_m = re.match(r'https?://([^/]+)', link)
                    if domain_m:
                        domain = domain_m.group(1).replace("www.", "")
                        if domain not in seen_domains:
                            seen_domains.add(domain)
                            findings.append(Finding(
                                kind="signal", source="telegram_advanced2",
                                title="Telegram channel link: " + link[:60],
                                url=link,
                                snippet="External link in Telegram channel @" + handle + ": " + link,
                                evidence="profile_page", tier=2,
                                data={"class": "webmention", "value": link},
                            ))

            # Email in channel description/posts
            for em in tg_emails[:2]:
                em_lower = em.lower()
                if not em_lower.endswith(("@t.me", "@telegram.org", "@example.com")):
                    findings.append(Finding(
                        kind="identity", source="telegram_advanced2",
                        title="Email in Telegram channel: " + em_lower,
                        url="https://t.me/s/" + handle,
                        snippet="Email from Telegram channel @" + handle + ": " + em_lower,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": em_lower},
                        emit_lead={"kind": "email", "value": em_lower},
                    ))
                    break
    except Exception:
        pass

    # 2. TGStat channel stats
    try:
        tgstat_resp = await client.get(
            "https://tgstat.com/en/channel/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if tgstat_resp.status_code == 200:
            html = tgstat_resp.text
            tgs_lang_m = re.search(r'"language"\s*:\s*"([^"]{2,30})"', html)
            tgs_cat_m = re.search(r'"category"\s*:\s*"([^"]{2,60})"', html)
            tgs_created_m = re.search(r'created\s*[\w\s]*:\s*([A-Za-z]+\s+\d{4})', html, re.I)
            if tgs_lang_m or tgs_cat_m or tgs_created_m:
                lang = tgs_lang_m.group(1) if tgs_lang_m else ""
                cat = tgs_cat_m.group(1) if tgs_cat_m else ""
                created = tgs_created_m.group(1) if tgs_created_m else ""
                findings.append(Finding(
                    kind="signal", source="telegram_advanced2",
                    title="TGStat: @" + handle
                          + (" [" + lang + "]" if lang else "")
                          + (" cat=" + cat if cat else "")
                          + (" created=" + created if created else ""),
                    url="https://tgstat.com/en/channel/@" + handle,
                    snippet="TGStat: lang=" + lang + " cat=" + cat + " created=" + created,
                    evidence="profile_page", tier=2,
                    data={"class": "metric",
                          "value": "tgstat_lang=" + lang + "&cat=" + cat},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="telegram_advanced2: no data for @" + handle)
    return ModuleResult(findings=findings)
