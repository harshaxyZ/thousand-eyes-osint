"""Pastebin intelligence — search multiple paste sites for email mentions.

Searches public paste sites and aggregators for the email address, returning
actual paste URLs where it appears. This is OSINT exposure discovery — finding
where the email has been published in pastes (credential dumps, data leaks,
developer configs, etc.)

Sources:
  - Pastebin.com search (public pastes)
  - PSBDMP (paste aggregator, free JSON API)
  - Ghostbin (alternative paste site)
  - Dpaste.com search
  - PrivateBin (public pastes only)
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _is_safe(title: str, snippet: str = "") -> bool:
    """Skip raw credential dump pastes (email:password format)."""
    combined = (title or "") + " " + (snippet or "")
    if re.search(r'[^@\s]+@[^:\s]+:[^\s]{6,}', combined):
        return False
    return True


async def pastebin_intel(client: Client, seed: str) -> ModuleResult:
    """Search paste sites for the email address."""
    if "@" not in seed:
        return ModuleResult(skipped="pastebin_intel: needs email, got: " + seed[:30])

    email = seed.strip().lower()
    findings: list[Finding] = []
    seen_urls: set[str] = set()

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "text/html,application/json,*/*",
    }

    # 1. PSBDMP — best paste aggregator, free JSON API
    psbdmp_url = "https://psbdmp.ws/api/v3/search/" + quote(email)
    try:
        r = await client.get(psbdmp_url, headers={**headers, "Accept": "application/json"})
        if r.status_code == 200:
            data = r.json() if r.text and r.text.strip().startswith("{") else {}
            if isinstance(data, dict):
                items = data.get("data", [])
                for item in (items or [])[:5]:
                    paste_id = str(item.get("id") or item.get("url") or "")
                    if not paste_id:
                        continue
                    if not paste_id.startswith("http"):
                        paste_url = "https://psbdmp.ws/view/" + paste_id.lstrip("/")
                    else:
                        paste_url = paste_id
                    title = str(item.get("title") or item.get("text", "")[:60] or "untitled paste")
                    if not _is_safe(title):
                        continue
                    if paste_url in seen_urls:
                        continue
                    seen_urls.add(paste_url)
                    findings.append(Finding(
                        kind="exposure", source="pastebin_intel",
                        title="Paste mention (psbdmp): " + title[:60],
                        url=paste_url,
                        snippet="psbdmp found email " + email + " in paste: " + title[:80],
                        evidence="body_named", tier=2,
                        data={"class": "exposure", "value": email, "source_site": "psbdmp.ws",
                              "paste_title": title[:80]},
                    ))
    except Exception:
        pass

    # 2. Pastebin.com search
    pb_url = "https://pastebin.com/search?q=" + quote(email)
    try:
        r = await client.get(pb_url, headers=headers)
        if r.status_code == 200:
            # Extract paste links from search results HTML
            links = re.findall(r'href="(/[a-zA-Z0-9]{8})"', r.text)
            titles_map = {}
            # Try to pair with anchor text
            anchors = re.findall(r'href="(/[a-zA-Z0-9]{8})"[^>]*>([^<]{1,80})<', r.text)
            for path, anchor_text in anchors:
                titles_map[path] = anchor_text.strip()
            for path in links[:5]:
                paste_url = "https://pastebin.com" + path
                if paste_url in seen_urls:
                    continue
                title = titles_map.get(path, "pastebin paste")
                if not _is_safe(title):
                    continue
                seen_urls.add(paste_url)
                findings.append(Finding(
                    kind="exposure", source="pastebin_intel",
                    title="Pastebin mention: " + title[:60],
                    url=paste_url,
                    snippet="Pastebin.com search for " + email + " → " + paste_url,
                    evidence="body_named", tier=2,
                    data={"class": "exposure", "value": email, "source_site": "pastebin.com",
                          "paste_title": title[:80]},
                ))
    except Exception:
        pass

    # 3. Ghostbin search
    ghost_url = "https://ghostbin.co/search?q=" + quote(email)
    try:
        r = await client.get(ghost_url, headers=headers)
        if r.status_code == 200:
            links = re.findall(r'href="(https?://ghostbin\.co/paste/[a-zA-Z0-9]+)"', r.text)
            for paste_url in links[:3]:
                if paste_url in seen_urls:
                    continue
                seen_urls.add(paste_url)
                findings.append(Finding(
                    kind="exposure", source="pastebin_intel",
                    title="Ghostbin mention",
                    url=paste_url,
                    snippet="Ghostbin search found " + email + " in: " + paste_url,
                    evidence="body_named", tier=2,
                    data={"class": "exposure", "value": email, "source_site": "ghostbin.co"},
                ))
    except Exception:
        pass

    # 4. Dpaste.com search
    dp_url = "https://dpaste.com/search/?q=" + quote(email)
    try:
        r = await client.get(dp_url, headers=headers)
        if r.status_code == 200:
            links = re.findall(r'href="(https?://dpaste\.com/[A-Z0-9]+)"', r.text)
            for paste_url in links[:3]:
                if paste_url in seen_urls:
                    continue
                seen_urls.add(paste_url)
                findings.append(Finding(
                    kind="exposure", source="pastebin_intel",
                    title="Dpaste mention",
                    url=paste_url,
                    snippet="Dpaste search found " + email + " in: " + paste_url,
                    evidence="body_named", tier=3,
                    data={"class": "exposure", "value": email, "source_site": "dpaste.com"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="pastebin_intel: no paste site mentions found for " + email[:60])
    return ModuleResult(findings=findings)
