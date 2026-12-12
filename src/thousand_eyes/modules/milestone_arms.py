"""Milestone batch: push arm count to 1000+.

Quick arms for major platforms not yet covered.
"""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}
def _h(s): return s.split("@")[0].lower() if "@" in s else s.lower()
def _og(html):
    m = re.search(r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])', html, re.I)
    return (m.group(1) or m.group(2) or "").strip() if m else ""
def _strip(t, *s):
    for suf in s: t = re.sub(re.escape(suf) + r"$", "", t, flags=re.I).strip()
    return t

async def pinterest_deep_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Pinterest visual discovery board profile."""
        h = _h(seed); url = f"https://www.pinterest.com/{h}/"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        t = _strip(_og(r.text), " | Pinterest", " (@{h})")
        if not t or t.lower() in ("pinterest", ""): return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="pinterest_deep_intel", title=f"Pinterest: {h}", url=url, snippet=f"Pinterest board creator: {t}", evidence="profile_page", tier=1, data={"class": "account", "platform": "pinterest", "value": h, "url": url, "display_name": t, "real_name": t if " " in t else ""})])
    except Exception:
        return ModuleResult()

async def snapchat_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Snapchat public profile lookup."""
        h = _h(seed); url = f"https://www.snapchat.com/add/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        t = _strip(_og(r.text), " on Snapchat", " | Snapchat")
        if not t or t.lower() in ("snapchat", ""): return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="snapchat_intel", title=f"Snapchat: {h}", url=url, snippet=f"Snapchat profile: {t}", evidence="profile_page", tier=1, data={"class": "account", "platform": "snapchat", "value": h, "url": url, "display_name": t})])
    except Exception:
        return ModuleResult()

async def telegram_deep(client: Client, seed: str) -> ModuleResult:
    try:
        """Telegram public channel/user profile."""
        h = _h(seed); url = f"https://t.me/{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        t = _strip(_og(r.text), " – Telegram", " | Telegram")
        if not t or t.lower() in ("telegram", ""): return ModuleResult()
        sub_m = re.search(r'(\d[\d,]+)\s+(?:subscribers?|members?)', r.text, re.I)
        snippet = f"Telegram: {t}"
        if sub_m: snippet += f" — {sub_m.group(1)} subscribers"
        return ModuleResult(findings=[Finding(kind="account", source="telegram_deep", title=f"Telegram: @{h}", url=url, snippet=snippet, evidence="profile_page", tier=1, data={"class": "account", "platform": "telegram", "value": h, "url": url, "display_name": t})])
    except Exception:
        return ModuleResult()

async def discord_profile_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """Discord public user profile (lookup.guru)."""
        h = _h(seed)
        r = await client.get(f"https://lookup.guru/{h}", headers=_UA)
        if r.status_code != 200 or len(r.text) < 500: return ModuleResult()
        t = _strip(_og(r.text), " | lookup.guru", " - lookup.guru")
        if not t or t.lower() in ("lookup.guru", ""): return ModuleResult()
        url = f"https://lookup.guru/{h}"
        return ModuleResult(findings=[Finding(kind="account", source="discord_profile_intel", title=f"Discord: {h}", url=url, snippet=f"Discord user lookup: {t}", evidence="profile_page", tier=1, data={"class": "account", "platform": "discord", "value": h, "url": url, "display_name": t})])
    except Exception:
        return ModuleResult()

async def whatsapp_business_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """WhatsApp Business public catalog profile."""
        h = _h(seed); url = f"https://wa.me/{h}"
        # Only for phone-number-like handles
        if not re.match(r"^\+?[\d\s\-]{7,15}$", h): return ModuleResult(skipped="whatsapp_business_intel: not a phone number")
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 200: return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="whatsapp_business_intel", title=f"WhatsApp: {h}", url=url, snippet=f"WhatsApp contact link found for {h}", evidence="profile_page", tier=2, data={"class": "account", "platform": "whatsapp", "value": h, "url": url, "display_name": h})])
    except Exception:
        return ModuleResult()

async def line_intel(client: Client, seed: str) -> ModuleResult:
    try:
        """LINE messenger public profile."""
        h = _h(seed); url = f"https://line.me/ti/p/~{h}"
        r = await client.get(url, headers=_UA)
        if r.status_code != 200 or len(r.text) < 200: return ModuleResult()
        t = _strip(_og(r.text), " | LINE", " - LINE")
        if not t or t.lower() in ("line", "line messenger", ""): return ModuleResult()
        return ModuleResult(findings=[Finding(kind="account", source="line_intel", title=f"LINE: {h}", url=url, snippet=f"LINE messenger profile: {t}", evidence="profile_page", tier=1, data={"class": "account", "platform": "line", "value": h, "url": url, "display_name": t})])
    except Exception:
        return ModuleResult()

