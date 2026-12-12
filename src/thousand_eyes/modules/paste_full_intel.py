"""Paste full intel — comprehensive paste site search for email exposure.

Searches three public paste aggregators and verifies first paste for credential patterns:
  1. PSBDMP (psbdmp.ws) — massive Pastebin dump aggregator, free JSON API
  2. Ghostbin — alternative paste site search
  3. SearX — meta-search engine for pastebin.com dorks (site:pastebin.com)
  4. First paste content fetch — checks for password patterns (never displays them)

No API keys required. Credential dump content is never displayed to the user.
"""

from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult

_PW_PATTERN = re.compile(r'[^\s@:]{3,}@[^\s@:]{3,}:[^\s]{6,}')


async def _psbdmp(client: Client, email: str) -> list[dict]:
    """PSBDMP aggregator — JSON API, no key."""
    url = "https://psbdmp.ws/api/search/" + quote(email)
    try:
        resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
    except Exception:
        return []
    if resp.status_code != 200:
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        items = data.get("data") or data.get("pastes") or []
    else:
        return []
    out = []
    for item in items[:6]:
        if not isinstance(item, dict):
            continue
        paste_id = str(item.get("id") or item.get("paste_id") or "")
        text = str(item.get("text") or item.get("title") or item.get("content") or "")[:80]
        date = str(item.get("time") or item.get("date") or "")[:20]
        paste_url = ("https://psbdmp.ws/view/" + paste_id.lstrip("/")) if paste_id and not paste_id.startswith("http") else paste_id
        out.append({"id": paste_id, "title": text, "date": date, "url": paste_url})
    return out


async def _ghostbin(client: Client, email: str) -> list[dict]:
    """Ghostbin search — alternative paste site."""
    url = "https://ghostbin.co/search"
    try:
        resp = await client.get(url, params={"q": email, "format": "json"},
                                headers={"User-Agent": "Mozilla/5.0"})
    except Exception:
        return []
    if resp.status_code not in (200, 201):
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    pastes = data.get("pastes") or data.get("results") or (data if isinstance(data, list) else [])
    out = []
    for p in pastes[:4]:
        if not isinstance(p, dict):
            continue
        paste_id = str(p.get("id") or p.get("key") or "")
        title = str(p.get("title") or p.get("lang") or "ghostbin paste")[:60]
        link = "https://ghostbin.co/" + paste_id if paste_id and not paste_id.startswith("http") else paste_id
        out.append({"id": paste_id, "title": title, "url": link})
    return out


async def _searx_pastebin(client: Client, email: str) -> list[dict]:
    """SearX instance — JSON search for email on pastebin.com."""
    url = "https://searx.be/search"
    try:
        resp = await client.get(url,
                                params={"q": email + " site:pastebin.com", "format": "json"},
                                headers={"User-Agent": "Mozilla/5.0",
                                         "Accept": "application/json"})
    except Exception:
        return []
    if resp.status_code not in (200, 201):
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    results = data.get("results") or []
    out = []
    for r in results[:4]:
        if not isinstance(r, dict):
            continue
        link = str(r.get("url") or "")
        title = str(r.get("title") or r.get("content") or "paste result")[:60]
        if "pastebin.com" in link:
            out.append({"url": link, "title": title})
    return out


async def _fetch_first_paste(client: Client, paste_url: str) -> bool:
    """Fetch first paste and check if it contains credential dump patterns.
    Returns True if credential dump patterns found (never shows content to user).
    """
    if not paste_url or not paste_url.startswith("http"):
        return False
    try:
        resp = await client.get(paste_url, headers={"User-Agent": "Mozilla/5.0"})
    except Exception:
        return False
    if resp.status_code != 200:
        return False
    text = resp.text[:4000]
    return bool(_PW_PATTERN.search(text))


async def paste_full_intel(client: Client, seed: str) -> ModuleResult:
    """Comprehensive paste site search for email exposure."""
    email = seed.strip()
    if "@" not in email or len(email) < 6:
        return ModuleResult(skipped="paste_full_intel: needs a valid email address")

    findings: list[Finding] = []
    first_paste_url = ""

    # 1. PSBDMP
    psbdmp_hits = await _psbdmp(client, email)
    for item in psbdmp_hits:
        paste_id = item.get("id") or "unknown"
        paste_url = item.get("url") or ""
        title = item.get("title") or "paste"
        date = item.get("date") or ""
        snippet = "psbdmp match" + (" date=" + date if date else "")
        if not first_paste_url and paste_url.startswith("http"):
            first_paste_url = paste_url
        findings.append(Finding(
            kind="breach", source="paste_full_intel",
            title=f"PASTE DUMP: {email} in paste {paste_id}",
            url=paste_url if paste_url.startswith("http") else "https://psbdmp.ws/",
            snippet=snippet,
            evidence="email_keyed", tier=1,
            data={"class": "paste", "breach": "psbdmp", "value": title[:80]},
        ))

    # 2. Ghostbin
    ghostbin_hits = await _ghostbin(client, email)
    for item in ghostbin_hits:
        paste_id = item.get("id") or "unknown"
        paste_url = item.get("url") or ""
        title = item.get("title") or "ghostbin paste"
        if not first_paste_url and paste_url.startswith("http"):
            first_paste_url = paste_url
        findings.append(Finding(
            kind="breach", source="paste_full_intel",
            title=f"PASTE DUMP: {email} in paste {paste_id}",
            url=paste_url if paste_url.startswith("http") else "https://ghostbin.co/",
            snippet="ghostbin match: " + title,
            evidence="email_keyed", tier=1,
            data={"class": "paste", "breach": "ghostbin", "value": title},
        ))

    # 3. SearX Pastebin dork
    searx_hits = await _searx_pastebin(client, email)
    for item in searx_hits:
        paste_url = item.get("url") or ""
        title = item.get("title") or "pastebin paste"
        paste_id = paste_url.split("/")[-1] if paste_url else "unknown"
        if not first_paste_url and paste_url.startswith("http"):
            first_paste_url = paste_url
        findings.append(Finding(
            kind="breach", source="paste_full_intel",
            title=f"PASTE DUMP: {email} in paste {paste_id}",
            url=paste_url if paste_url.startswith("http") else "https://pastebin.com/",
            snippet="searx dork: pastebin.com match",
            evidence="email_keyed", tier=1,
            data={"class": "paste", "breach": "pastebin_searx", "value": title},
        ))

    # 4. Fetch first paste to check for credential dump patterns
    if first_paste_url and findings:
        has_creds = await _fetch_first_paste(client, first_paste_url)
        if has_creds:
            findings.append(Finding(
                kind="breach", source="paste_full_intel",
                title="Credential dump pattern detected in paste",
                url=first_paste_url,
                snippet="paste contains email:password format lines (content not shown)",
                evidence="email_keyed", tier=1,
                data={"class": "credential_dump", "breach": "paste_credential_pattern",
                      "has_password": True,
                      "data_classes": "emails; passwords"},
            ))

    return ModuleResult(findings=findings, checked=max(1, len(psbdmp_hits) + len(ghostbin_hits) + len(searx_hits)))
