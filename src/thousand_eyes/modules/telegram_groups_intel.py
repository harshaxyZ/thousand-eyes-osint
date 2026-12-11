"""Telegram group/channel intelligence — public groups indexed by search services.

Finding public Telegram channels and groups by username or topic:
  1. TGStat.com (channel analytics):
     GET https://tgstat.com/channel/@{handle}
     Returns: member count, avg views, post frequency, language, category
     All public Telegram channels are indexed here

  2. Telemetrio (channel analytics):
     GET https://telemetr.io/en/channels/{handle}
     Returns: member count, monthly growth, active users

  3. TelegramDB (community search):
     GET https://telegramdb.org/search/{handle}
     Large index of public groups and channels

  4. Lyzem (search engine for Telegram):
     GET https://lyzem.com/search?q={handle}&section=channels
     Returns: channel list from search

  5. T.me public preview (official):
     GET https://t.me/{handle}
     Returns: og:title (channel name), og:description (description + member count)
     "12,345 members" in description → confirms active channel

  6. Combot analytics (automated Telegram analytics):
     GET https://combot.org/channel/@{handle}
     Returns: message count, activity metrics

The goal: for any person, find channels they run, groups they're in,
and extract names/usernames/contacts from channel descriptions.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def telegram_groups_intel(client: Client, seed: str) -> ModuleResult:
    """Telegram channel/group analytics via TGStat, Telemetrio, official preview."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="telegram_groups_intel: no handle")

    findings: list[Finding] = []

    # 1. Official T.me preview (keyless)
    try:
        tm_resp = await client.get(
            "https://t.me/" + handle,
            headers={"User-Agent": "TelegramBot (like TwitterBot)"},
            timeout=4.0,
            follow_redirects=True,
        )
        if tm_resp.status_code == 200:
            html = tm_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{1,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{1,500})"', html)

            if og_title_m:
                ch_name = og_title_m.group(1).strip()
                ch_desc = og_desc_m.group(1).strip() if og_desc_m else ""

                # Extract member count
                member_m = re.search(r'([\d,]+)\s+(?:members?|subscribers?|participants?)', ch_desc, re.I)
                member_count = member_m.group(1).replace(",", "") if member_m else ""

                if ch_name and ch_name != handle:
                    findings.append(Finding(
                        kind="account", source="telegram_groups_intel",
                        title="Telegram: " + ch_name
                              + (" (" + member_count + " members)" if member_count else ""),
                        url="https://t.me/" + handle,
                        snippet="Telegram: name=" + ch_name + " desc=" + ch_desc[:80],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "telegram"},
                    ))

                # Email in description
                if ch_desc:
                    emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', ch_desc)
                    for em in emails[:1]:
                        em_lower = em.lower()
                        findings.append(Finding(
                            kind="identity", source="telegram_groups_intel",
                            title="Email in Telegram channel: " + em_lower,
                            url="https://t.me/" + handle,
                            snippet="Email from Telegram channel description: " + em_lower,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": em_lower},
                            emit_lead={"kind": "email", "value": em_lower},
                        ))

                    # Website links in description
                    urls_in_desc = re.findall(r'https?://[^\s]{5,80}', ch_desc)
                    for url in urls_in_desc[:1]:
                        if "t.me" not in url:
                            findings.append(Finding(
                                kind="signal", source="telegram_groups_intel",
                                title="Telegram channel link: " + url[:60],
                                url=url,
                                snippet="URL in Telegram channel desc: " + url,
                                evidence="profile_page", tier=2,
                                data={"class": "webmention"},
                            ))
    except Exception:
        pass

    # 2. TGStat channel analytics
    try:
        tgs_resp = await client.get(
            "https://tgstat.com/channel/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if tgs_resp.status_code == 200:
            html = tgs_resp.text
            # Extract stats from TGStat
            subs_m = re.search(r'"subs(?:cribers?)?"\s*:\s*"?([\d,]+)"?', html, re.I)
            if not subs_m:
                subs_m = re.search(r'([\d,]+)\s*subscribers', html, re.I)
            avg_views_m = re.search(r'avg\s*views[:\s]*([\d,]+)', html, re.I)
            category_m = re.search(r'"category":\s*"([^"]{2,40})"', html)

            if subs_m:
                subs = subs_m.group(1).replace(",", "")
                findings.append(Finding(
                    kind="signal", source="telegram_groups_intel",
                    title="TGStat: @" + handle + " — " + subs + " subscribers",
                    url="https://tgstat.com/channel/@" + handle,
                    snippet="TGStat: subscribers=" + subs
                            + " avg_views=" + (avg_views_m.group(1) if avg_views_m else "N/A"),
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "subscribers=" + subs},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="telegram_groups_intel: no data for Telegram: @" + handle)
    return ModuleResult(findings=findings)
