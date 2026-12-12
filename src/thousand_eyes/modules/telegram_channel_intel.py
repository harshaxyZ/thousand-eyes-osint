"""Telegram channel/group intelligence — public channel preview.

Sources:
  1. t.me/{handle} — standard Telegram preview page
     og:title for channel/group name and member count
     og:description for channel description text
  2. t.me/s/{handle} — public channel posts preview (subscriber count + posts)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str, prop: str) -> str:
    m = re.search(
        r'<meta[^>]+property=["\']' + re.escape(prop) + r'["\'][^>]+content=["\']([^"\']{1,300})["\']',
        html, re.IGNORECASE)
    if not m:
        m = re.search(
            r'<meta[^>]+content=["\']([^"\']{1,300})["\'][^>]+property=["\']' + re.escape(prop) + r'["\']',
            html, re.IGNORECASE)
    return m.group(1).strip() if m else ""


async def telegram_channel_intel(client: Client, seed: str) -> ModuleResult:
    """Telegram channel/group: og:title (name + members) + og:description + public posts."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="telegram_channel_intel: no handle")

    findings: list[Finding] = []

    # 1. Standard Telegram preview page
    try:
        resp = await client.get(
            "https://t.me/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            og_title = _og(html, "og:title")
            og_desc = _og(html, "og:description")

            # Also check tgme_page_title for the channel name
            page_title_m = re.search(
                r'tgme_page_title[^>]*>\s*<span[^>]*>([^<]+)</span>', html)
            # Member/subscriber count from tgme_page_extra
            member_m = re.search(
                r'tgme_page_extra[^>]*>([^<]*(?:\d[\d,\s]*\s*(?:member|subscriber|follower|online))[^<]*)<',
                html, re.IGNORECASE)

            channel_name = og_title or (page_title_m.group(1).strip() if page_title_m else "")
            description = og_desc[:120] if og_desc else ""
            members = member_m.group(1).strip()[:60] if member_m else ""

            if channel_name:
                snippet_parts = ["handle=@" + handle, "name=" + channel_name]
                if members:
                    snippet_parts.append("members=" + members)
                if description:
                    snippet_parts.append("desc=" + description[:50])

                findings.append(Finding(
                    kind="account", source="telegram_channel_intel",
                    title="Telegram Channel: @" + handle + " → " + channel_name,
                    url="https://t.me/" + handle,
                    snippet="Telegram: " + " | ".join(snippet_parts),
                    evidence="page_check", tier=1,
                    data={"class": "account", "platform": "telegram",
                          "value": handle, "channel_name": channel_name,
                          "members": members, "description": description},
                ))
    except Exception:
        pass

    # 2. t.me/s/{handle} — public channel posts preview
    try:
        resp2 = await client.get(
            "https://t.me/s/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp2.status_code == 200:
            html2 = resp2.text
            og_title2 = _og(html2, "og:title")
            og_desc2 = _og(html2, "og:description")

            # Subscriber count from page content
            sub_m = re.search(
                r'([\d,\s]+\s*(?:subscriber|member|follower))', html2, re.IGNORECASE)
            members2 = sub_m.group(1).strip()[:60] if sub_m else ""

            channel_name2 = og_title2 or handle
            if og_title2 and not findings:
                snippet = "Telegram public channel: @" + handle + " name=" + channel_name2
                if members2:
                    snippet += " " + members2
                findings.append(Finding(
                    kind="account", source="telegram_channel_intel",
                    title="Telegram Public Channel: @" + handle + " → " + channel_name2,
                    url="https://t.me/s/" + handle,
                    snippet=snippet,
                    evidence="page_check", tier=1,
                    data={"class": "account", "platform": "telegram",
                          "value": handle, "channel_name": channel_name2,
                          "subscribers": members2,
                          "description": og_desc2[:100] if og_desc2 else ""},
                ))
            elif members2 and findings:
                # Enrich existing finding with subscriber count from /s/ preview
                for f in findings:
                    if "members=" not in f.snippet and f.source == "telegram_channel_intel":
                        f.snippet += " subscribers=" + members2
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="telegram_channel_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
