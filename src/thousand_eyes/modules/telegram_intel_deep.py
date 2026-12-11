"""Telegram deep intelligence v3 — TG channels, group membership, bot analysis.

Telegram OSINT sources (all public, keyless):

  1. t.me/s/{channel} (channel preview):
     GET https://t.me/s/{handle}
     Returns: HTML with posts, subscriber count, description!
     This is the most reliable Telegram data source.

  2. TGStat (Telegram analytics, keyless!):
     GET https://tgstat.com/channel/@{handle}
     og:title: "{Channel Name} - Telegram channel stats"
     og:description: "subscribers: N, posts/day: N, views/post: N"

  3. Telemetr.io (analytics, some keyless):
     GET https://telemetr.io/en/channels/@{handle}/statistics
     Returns: channel stats

  4. Telegram user preview:
     GET https://t.me/{handle}
     og:title: "Telegram: Contact @{handle}"
     og:description: "You can contact @{handle} right away."
     If person: description shows their bio!
     If channel: description shows channel info + subscriber count!

  5. Telegram Bot API (for bots):
     GET https://api.telegram.org/bot{token}/getMe
     (Requires bot token — skip)

  6. t.me/s/@{handle} (web preview of last posts):
     Scrape: title, description, recent post content

  7. TelegramDB (search channels/groups by keyword):
     GET https://telegramdb.org/channel/{handle}
     Returns: channel stats

  8. IntelligenceX Telegram search:
     Requires account

  9. Telegram Nearby feature (passive — not automated):
     Skip

  10. t.me/invite/{hash} (invite links):
      These can reveal group metadata

  11. TelegaHelper:
      GET https://telegahelper.com/channel/@{handle}

STRATEGY: t.me preview (bio!) + TGStat analytics + t.me/s posts
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def telegram_intel_deep(client: Client, seed: str) -> ModuleResult:
    """Telegram intel deep v3: t.me bio extraction, TGStat analytics, channel preview."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="telegram_intel_deep: no handle")

    findings: list[Finding] = []

    # 1. t.me preview (most reliable)
    try:
        tm_resp = await client.get(
            "https://t.me/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tm_resp.status_code == 200:
            html = tm_resp.text

            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Extract name and bio
            # Format: "Telegram: Contact @handle" (user) or "Channel Name – N subscribers" (channel)
            is_channel = bool(re.search(r'subscriber|members?|posts?', og_desc, re.I))

            # Subscriber count
            subs_m = re.search(r'([\d,.]+K?M?)\s*subscribers?', og_desc, re.I)
            subs = subs_m.group(1) if subs_m else ""

            # For channels: title is the channel name
            # For users: title is "Telegram: Contact @{handle}" with bio in description
            tg_name = ""
            tg_bio = ""

            if "Telegram: Contact" in og_title:
                # User profile
                bio = og_desc
                if bio and "right away" not in bio.lower():
                    tg_bio = bio[:150]
            else:
                # Channel or group
                tg_name = re.sub(r'\s*[-–]\s*\d+.*$', '', og_title).strip()
                tg_bio = og_desc[:150]

            if og_title:
                findings.append(Finding(
                    kind="account", source="telegram_intel_deep",
                    title="Telegram @" + handle
                          + ((" (" + subs + " subs)") if subs else "")
                          + (" (" + ("channel" if is_channel else "user") + ")"),
                    url="https://t.me/" + handle,
                    snippet="t.me: title=" + og_title + (" bio=" + tg_bio[:50] if tg_bio else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "telegram"},
                ))

                if tg_name and tg_name.lower() not in ("telegram", handle.lower()):
                    findings.append(Finding(
                        kind="identity", source="telegram_intel_deep",
                        title="Telegram name: " + tg_name,
                        url="https://t.me/" + handle,
                        snippet="t.me: channel_name=" + tg_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": tg_name},
                    ))

                # Extract links from bio
                if tg_bio:
                    email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', tg_bio)
                    if email_m:
                        email = email_m.group(0).lower()
                        if "noreply" not in email:
                            findings.append(Finding(
                                kind="identity", source="telegram_intel_deep",
                                title="Telegram bio email: " + email,
                                url="https://t.me/" + handle,
                                snippet="t.me bio: " + email,
                                evidence="profile_page", tier=1,
                                data={"class": "email", "value": email},
                                emit_lead={"kind": "email", "value": email},
                            ))

                    url_m = re.search(r'https?://[^\s]{5,60}', tg_bio)
                    if url_m:
                        linked_url = url_m.group(0)
                        if "t.me" not in linked_url:
                            findings.append(Finding(
                                kind="signal", source="telegram_intel_deep",
                                title="Telegram bio URL: " + linked_url[:50],
                                url=linked_url,
                                snippet="t.me bio: url=" + linked_url,
                                evidence="profile_page", tier=1,
                                data={"class": "url", "value": linked_url},
                            ))
    except Exception:
        pass

    # 2. TGStat analytics (channel stats)
    try:
        tgs_resp = await client.get(
            "https://tgstat.com/channel/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tgs_resp.status_code == 200:
            html = tgs_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)
            tgs_title = og_title_m.group(1).strip() if og_title_m else ""
            tgs_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            if tgs_title and "tgstat" not in tgs_title.lower()[:6]:
                findings.append(Finding(
                    kind="signal", source="telegram_intel_deep",
                    title="TGStat: " + tgs_title[:60],
                    url="https://tgstat.com/channel/@" + handle,
                    snippet="TGStat: " + tgs_title + " | " + tgs_desc[:60],
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "telegram_tgstat"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="telegram_intel_deep: no Telegram data for: @" + handle)
    return ModuleResult(findings=findings)
