"""Telegram channel/group OSINT — public channel search and profile scrape.

Telegram channels and groups are increasingly used for community building.
Public channels expose:
  - Channel name and description
  - Subscriber count
  - Creation date (inferred from message ID)
  - Admin username (sometimes linked in bio)
  - Preview messages (first 5 public posts)

Endpoints:
  - t.me/{handle} → HTML profile page
  - t.me/s/{handle} → preview page with posts
  - Telegram Bot API: getChat (not needed without token)
  - tgstat.com public stats (HTML scrape)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def telegram_channel(client: Client, seed: str) -> ModuleResult:
    """Scrape Telegram channel/group public profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="telegram_channel: no handle")

    findings: list[Finding] = []
    tme_url = "https://t.me/" + handle
    preview_url = "https://t.me/s/" + handle

    # 1. Main profile page
    try:
        resp = await client.get(tme_url, timeout=5.0, follow_redirects=True)
        if resp.status_code != 200:
            return ModuleResult(error="telegram_channel: HTTP " + str(resp.status_code) + " for @" + handle)

        text = resp.text

        # Channel/group name
        name_m = re.search(r'<div class="tgme_page_title"[^>]*><span[^>]*>([^<]+)</span>', text)
        # Description
        desc_m = re.search(r'<div class="tgme_page_description"[^>]*>(.*?)</div>', text, re.DOTALL)
        # Subscriber/member count
        count_m = re.search(r'<div class="tgme_page_extra"[^>]*>(.*?)</div>', text, re.DOTALL)

        channel_name = (name_m.group(1).strip() if name_m else handle)
        raw_desc = (desc_m.group(1) if desc_m else "")
        description = re.sub(r"<[^>]+>", " ", raw_desc).strip()
        description = re.sub(r"\s+", " ", description)
        raw_count = (count_m.group(1) if count_m else "")
        count_text = re.sub(r"<[^>]+>", "", raw_count).strip()

        # Determine if this is a channel or group
        is_channel = "subscribers" in count_text.lower() or "members" not in count_text.lower()
        entity_type = "channel" if is_channel else "group"

        findings.append(Finding(
            kind="account", source="telegram_channel",
            title="Telegram " + entity_type + ": @" + handle + " (" + channel_name + ")",
            url=tme_url,
            snippet=("name=" + channel_name + " " + count_text[:40]),
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": "telegram_" + entity_type,
                  "constellation": ["telegram"]},
        ))

        if description and len(description) > 5:
            findings.append(Finding(
                kind="identity", source="telegram_channel",
                title="Telegram bio: " + description[:80],
                url=tme_url,
                snippet="description=" + description[:200],
                evidence="profile_page", tier=2,
                data={"class": "bio", "value": description[:300]},
            ))
            # Extract links from description
            links = re.findall(r"https?://\S+", description)
            for link in links[:3]:
                link = link.rstrip(".,)")
                findings.append(Finding(
                    kind="signal", source="telegram_channel",
                    title="Telegram bio link: " + link[:60],
                    url=link,
                    snippet="Link in Telegram bio: " + link,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": link},
                ))
            # Extract email
            emails = re.findall(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", description)
            for email in emails[:2]:
                findings.append(Finding(
                    kind="identity", source="telegram_channel",
                    title="Telegram bio email: " + email,
                    url=tme_url,
                    snippet="Email in Telegram bio: " + email,
                    evidence="profile_page", tier=2,
                    data={"class": "email", "value": email,
                          "emit_lead": {"kind": "email", "value": email}},
                ))
            # Extract other @handles
            tg_handles = re.findall(r"@([\w]{3,32})", description)
            for tg_h in tg_handles[:3]:
                if tg_h.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="telegram_channel",
                        title="Telegram bio @" + tg_h,
                        url="https://t.me/" + tg_h,
                        snippet="Telegram handle in bio: @" + tg_h,
                        evidence="profile_page", tier=2,
                        data={"class": "handle", "value": tg_h, "platform": "telegram"},
                    ))

    except Exception as exc:
        return ModuleResult(error="telegram_channel: " + describe(exc))

    # 2. Preview posts (t.me/s/{handle})
    try:
        prev_resp = await client.get(preview_url, timeout=6.0, follow_redirects=True)
        if prev_resp.status_code == 200:
            prev_text = prev_resp.text
            # Extract message count from first message ID
            msg_ids = re.findall(r'data-post="[^/]+/(\d+)"', prev_text)
            if msg_ids:
                latest_id = max(int(x) for x in msg_ids)
                findings.append(Finding(
                    kind="signal", source="telegram_channel",
                    title="Telegram post count (est.): ~" + str(latest_id),
                    url=preview_url,
                    snippet="Latest message ID ~" + str(latest_id) + " (approx post count)",
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": "~" + str(latest_id) + " posts",
                          "field": "history"},
                ))
    except Exception:
        pass

    return ModuleResult(findings=findings)
