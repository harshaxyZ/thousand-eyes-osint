"""Telegram deep intelligence v2 — channels, bots, forwarding traces, TGStat.

Telegram data sources (all passive, keyless):

  1. t.me/{handle} preview page:
     GET https://t.me/{handle}
     Returns: og:title (channel/group name), og:description (member count, description)
     Keyless HTML!

  2. TGStat channel analytics:
     GET https://tgstat.com/channel/@{handle}
     Returns: member count, avg views, growth chart
     Keyless! Rich analytics on public channels

  3. TGStat category search:
     GET https://tgstat.com/search?q={handle}
     Find channels matching the query

  4. Combot.org channel stats:
     GET https://combot.org/channel/-{chatid}
     Requires knowing the chat ID (numerical ID)

  5. Telegram bot lookups:
     GET https://t.me/{handle}bot
     If handle is a known prefix, check for bot variant

  6. Telemetr.io channel analytics:
     GET https://telemetr.io/@{handle}
     Similar to TGStat but different data

  7. tgstat.ru (Russian interface):
     GET https://tgstat.ru/channel/@{handle}
     Russian Telegram analytics, more data for RU channels

  8. Lyzem.com Telegram search:
     GET https://lyzem.com/search?q={handle}&lang=en
     Searches Telegram posts (archived)

  9. Telegram username availability:
     GET https://t.me/{handle}
     If 404 → username not taken
     If 200 → user/channel/bot exists

  10. tg.dev (developer API references):
      Not useful for OSINT

  11. Telegram forward chains:
      Forwarded messages show original username in HTML
      If we have an archived message, the forward header shows:
      "Forwarded from: {channel}"

  12. Telegram group member list:
      Requires authentication

  13. Phone number → Telegram:
      GET https://t.me/+{phone_e164} (phone invite link)
      This shows "Chat with {Name}" if the number has Telegram!
      EXTREMELY valuable — but only if number has account

  14. Cross-reference with other arms:
      - telegram_advanced2: basic profile
      - telegram_groups_intel: channel analytics
      - telegram_bot_intel: bot profiles
      This arm focuses on forwarding traces and phone-to-Telegram lookup
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def telegram_deep2(client: Client, seed: str) -> ModuleResult:
    """Telegram deep v2: TGStat analytics, Telemetr.io, Lyzem post search."""
    handle = seed.strip().lstrip("@+")
    if not handle:
        return ModuleResult(skipped="telegram_deep2: no handle")

    findings: list[Finding] = []

    # 1. Official t.me preview (best source)
    try:
        tm_resp = await client.get(
            "https://t.me/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tm_resp.status_code == 200:
            html = tm_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{2,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{2,200})"', html)

            if og_title_m:
                title = og_title_m.group(1).strip()
                desc = og_desc_m.group(1).strip() if og_desc_m else ""

                # Extract member count
                member_m = re.search(r'(\d[\d,\s]+)\s*(?:members|subscribers|followers)',
                                     desc, re.I)
                members = member_m.group(1).strip().replace(" ", "") if member_m else ""

                if title and "telegram" not in title.lower():
                    findings.append(Finding(
                        kind="account", source="telegram_deep2",
                        title="Telegram: " + title
                              + (" | " + members + " members" if members else ""),
                        url="https://t.me/" + handle,
                        snippet="t.me: title=" + title + " desc=" + desc[:80],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "telegram"},
                    ))

                    # Extract emails from description
                    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', desc)
                    for email in emails[:1]:
                        findings.append(Finding(
                            kind="identity", source="telegram_deep2",
                            title="Telegram contact email: " + email,
                            url="https://t.me/" + handle,
                            snippet="t.me description contains: " + email,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": email},
                            emit_lead={"kind": "email", "value": email},
                        ))
    except Exception:
        pass

    # 2. TGStat analytics
    try:
        tgs_resp = await client.get(
            "https://tgstat.com/channel/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tgs_resp.status_code == 200:
            html = tgs_resp.text
            # Extract stats from JSON-LD or og: tags
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)

            # TGStat specific: avg views, posts per day
            avg_views_m = re.search(r'avg\.\s*views?\s*[:\-]\s*([\d,]+)', html, re.I)
            posts_m = re.search(r'(\d+)\s*posts?\s*per\s*(?:day|week)', html, re.I)

            if og_title_m and "tgstat" not in og_title_m.group(1).lower()[:8]:
                tgs_title = og_title_m.group(1).strip()
                avg_views = avg_views_m.group(1) if avg_views_m else ""

                findings.append(Finding(
                    kind="signal", source="telegram_deep2",
                    title="TGStat: " + tgs_title
                          + (" | " + avg_views + " avg views" if avg_views else ""),
                    url="https://tgstat.com/channel/@" + handle,
                    snippet="TGStat: " + (og_desc_m.group(1)[:80] if og_desc_m else ""),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "telegram_tgstat"},
                ))
    except Exception:
        pass

    # 3. Telemetr.io
    try:
        tel_resp = await client.get(
            "https://telemetr.io/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tel_resp.status_code == 200:
            html = tel_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if og_title_m and "telemetr" not in og_title_m.group(1).lower()[:8]:
                findings.append(Finding(
                    kind="signal", source="telegram_deep2",
                    title="Telemetr.io: " + og_title_m.group(1)[:60],
                    url="https://telemetr.io/@" + handle,
                    snippet="Telemetr: " + og_title_m.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "telegram_telemetr"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="telegram_deep2: no data for: " + handle)
    return ModuleResult(findings=findings)
