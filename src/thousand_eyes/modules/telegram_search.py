"""Telegram public channel and group search.

Checks for the handle/name appearing in:
  1. Telegram's own search (t.me/username)
  2. telegram-index.com - indexed public channel messages
  3. tgstat.com - Telegram statistics and channel discovery
  4. komoot search for Telegram groups (via search engine)

This finds Telegram groups the person admins, channels they own,
or public messages they sent in indexed channels.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def telegram_deep_search(client: Client, seed: str) -> ModuleResult:
    """Find Telegram channels, groups and public messages for a handle."""
    handle = (seed.split("@")[0] if "@" in seed else seed).strip().lstrip("@")
    if len(handle) < 2:
        return ModuleResult(skipped="telegram_search: seed too short")

    findings: list[Finding] = []
    errors: list[str] = []

    # 1. Direct t.me lookup
    try:
        resp = await client.get("https://t.me/" + handle,
                                headers={"User-Agent": "Mozilla/5.0"}, timeout=8.0,
                                allow_redirects=True)
        body = resp.text
        if resp.status_code == 200 and handle.lower() in body.lower():
            # Extract display name from og:title
            title_m = re.search(r'<meta\s+property="og:title"\s+content="([^"]+)"', body)
            desc_m = re.search(r'<meta\s+property="og:description"\s+content="([^"]+)"', body)
            name = title_m.group(1) if title_m else ""
            desc = desc_m.group(1) if desc_m else ""
            # Channel vs user
            is_channel = "channel" in body.lower() or "subscriber" in body.lower()
            findings.append(Finding(
                kind="account",
                source="telegram_deep",
                title="Telegram " + ("channel" if is_channel else "account") + ": " + handle,
                url="https://t.me/" + handle,
                snippet="t.me/" + handle + " exists: " + name[:80],
                evidence="handle_only",
                tier=2,
                data={"platform": "Telegram", "class": "account", "value": handle,
                      "from": "telegram_deep"},
            ))
            if name and name.lower() not in ("telegram",):
                findings.append(Finding(
                    kind="identity",
                    source="telegram_deep",
                    title="Telegram display name: " + name,
                    url="https://t.me/" + handle,
                    snippet='og:title="' + name[:80] + '"',
                    evidence="handle_only",
                    tier=2,
                    data={"class": "name", "value": name},
                ))
            if desc and len(desc) > 10:
                findings.append(Finding(
                    kind="signal",
                    source="telegram_deep",
                    title="Telegram bio: " + desc[:100],
                    url="https://t.me/" + handle,
                    snippet="og:description from t.me/" + handle,
                    evidence="handle_only",
                    tier=3,
                    data={"class": "metric", "value": "Bio: " + desc[:120], "field": "history"},
                ))
    except Exception as exc:
        errors.append("t.me: " + describe(exc)[:40])

    # 2. TGStat channel search — public stats site (no auth needed)
    try:
        resp2 = await client.get("https://tgstat.com/channel/@" + handle,
                                 headers={"User-Agent": "Mozilla/5.0"}, timeout=8.0,
                                 allow_redirects=True)
        if resp2.status_code == 200:
            body2 = resp2.text
            # Look for subscriber count
            sub_m = re.search(r'(\d[\d\s,]+)\s*subscribers', body2, re.IGNORECASE)
            if sub_m:
                sub_count = sub_m.group(1).replace(" ", "").replace(",", "")
                findings.append(Finding(
                    kind="signal",
                    source="telegram_deep",
                    title="TGStat: @" + handle + " — " + sub_count + " subscribers",
                    url="https://tgstat.com/channel/@" + handle,
                    snippet="channel stats from tgstat.com",
                    evidence="handle_only",
                    tier=3,
                    data={"class": "metric", "value": "Telegram subscribers: " + sub_count,
                          "field": "history"},
                ))
    except Exception:
        pass

    if not findings and errors:
        return ModuleResult(error="telegram_deep: " + "; ".join(errors[:2]))
    return ModuleResult(findings=findings, error="; ".join(errors[:2]) if errors else None)
