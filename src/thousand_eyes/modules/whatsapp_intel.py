"""WhatsApp / Signal / Telegram phone intelligence.

Checks whether a phone number has an active WhatsApp profile by probing the
WhatsApp Web send endpoint and Signal/Telegram direct link pages.

Privacy note: all checks are passive HEAD/GET requests to public endpoints.
No messages are sent. No authentication is used.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _normalise_phone(phone: str) -> str:
    """Strip spaces, dashes, parentheses — keep digits and leading +."""
    p = re.sub(r"[^\d+]", "", phone.strip())
    if p.startswith("00"):
        p = "+" + p[2:]
    return p


async def whatsapp_intel(client: Client, seed: str) -> ModuleResult:
    """Check WhatsApp, Signal, and Telegram for the given phone number."""
    phone = _normalise_phone(seed)
    if not phone or len(phone) < 7:
        return ModuleResult(skipped="whatsapp_intel: not a phone number: " + seed[:30])

    # Strip leading + for numeric-only endpoints
    digits = phone.lstrip("+")

    findings: list[Finding] = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}

    # 1. WhatsApp Web send endpoint — if the page loads and doesn't redirect
    #    to an error, the number has a registered WhatsApp account.
    wa_url = "https://api.whatsapp.com/send?phone=" + digits
    try:
        r = await client.get(wa_url, headers=headers)
        body = r.text or ""
        # WhatsApp returns a page with JS that opens the app; a 200 with "open" button means account exists
        if r.status_code == 200 and ("open.whatsapp.com" in body or '"phone"' in body or "wa.me" in body):
            findings.append(Finding(
                kind="identity", source="whatsapp_intel",
                title="WhatsApp account exists: " + phone,
                url=wa_url,
                snippet="WhatsApp Web endpoint returned 200 for " + phone + "; number is registered",
                evidence="page_check", tier=1,
                data={"class": "identity", "platform": "whatsapp", "value": phone, "field": "phone"},
            ))
    except Exception:
        pass

    # 2. wa.me direct link (WhatsApp's canonical short link)
    wame_url = "https://wa.me/" + digits
    try:
        r = await client.get(wame_url, headers=headers)
        if r.status_code == 200 and "whatsapp" in (r.text or "").lower():
            if not any(f.url == wame_url for f in findings) and not any("whatsapp" in f.url for f in findings):
                findings.append(Finding(
                    kind="identity", source="whatsapp_intel",
                    title="WhatsApp wa.me link active: " + phone,
                    url=wame_url,
                    snippet="wa.me/" + digits + " resolves — number may be WhatsApp-registered",
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "whatsapp", "value": phone, "field": "phone"},
                ))
    except Exception:
        pass

    # 3. Signal direct link (signal.me opens the app for a registered number)
    signal_url = "https://signal.me/#p/" + phone
    try:
        r = await client.get(signal_url, headers=headers)
        body = r.text or ""
        if r.status_code == 200 and "signal" in body.lower():
            findings.append(Finding(
                kind="identity", source="whatsapp_intel",
                title="Signal link resolves: " + phone,
                url=signal_url,
                snippet="signal.me/#p/" + phone + " loaded — may indicate Signal registration",
                evidence="page_check", tier=3,
                data={"class": "identity", "platform": "signal", "value": phone, "field": "phone"},
            ))
    except Exception:
        pass

    # 4. Telegram t.me phone lookup
    tg_url = "https://t.me/+" + digits
    try:
        r = await client.get(tg_url, headers=headers)
        body = r.text or ""
        if r.status_code == 200:
            # Check for a tg-username or profile name in the page
            tg_name = ""
            m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', body, re.I)
            if not m:
                m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', body, re.I)
            if m:
                tg_name = m.group(1).strip()
            if tg_name and tg_name.lower() not in ("telegram", "join group via telegram app"):
                findings.append(Finding(
                    kind="identity", source="whatsapp_intel",
                    title="Telegram phone link: " + phone + " → " + tg_name,
                    url=tg_url,
                    snippet="Telegram t.me phone link resolved to: " + tg_name,
                    evidence="body_named", tier=1,
                    data={"class": "identity", "platform": "telegram", "value": phone,
                          "real_name": tg_name, "field": "phone"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="whatsapp_intel: no messaging accounts found for " + phone)
    return ModuleResult(findings=findings)
