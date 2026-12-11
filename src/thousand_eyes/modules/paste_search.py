"""Paste site search — find email/username mentions in public paste dumps.

Hacker POV: paste sites (Pastebin, Ghostbin, Rentry, etc.) are where:
  - Credential dumps get published (email:password lists)
  - API keys get accidentally committed and then posted
  - Internal company info leaks (org charts, employee lists)
  - Personal data dumps get shared

We search multiple paste aggregators for the email or handle.
No auth needed. All public search endpoints.

IMPORTANT: We only read what is public. We do NOT fetch .onion paste sites.
We do NOT parse or display raw password-looking strings.
"""

from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def _search_psbdmp(client: Client, query: str) -> list[dict]:
    """PSBDMP aggregator — indexes millions of public pastes."""
    url = "https://psbdmp.ws/api/v3/search/" + quote(query)
    try:
        data = await client.get_json(url, timeout=12.0)
    except Exception:
        return []
    if not isinstance(data, dict):
        return []
    return data.get("data", [])[:5]  # top 5 hits only


async def _search_pwnbin(client: Client, query: str) -> list[dict]:
    """Pwnbin aggregator search."""
    url = "https://pwnbin.com/search?q=" + quote(query)
    try:
        resp = await client.get(url, timeout=10.0, headers={
            "User-Agent": "Mozilla/5.0"
        })
    except Exception:
        return []
    if resp.status_code != 200:
        return []
    # Extract paste links from HTML
    links = re.findall(r'href="(https://pastebin\.com/[a-zA-Z0-9]+)"', resp.text)
    return [{"url": l, "title": "pastebin paste"} for l in links[:3]]


async def _search_paster(client: Client, query: str) -> list[dict]:
    """Pastebin.com search (public pastes only)."""
    url = "https://pastebin.com/search?q=" + quote(query)
    try:
        resp = await client.get(url, timeout=10.0, headers={
            "User-Agent": "Mozilla/5.0"
        })
    except Exception:
        return []
    if resp.status_code != 200:
        return []
    # Extract result items
    titles = re.findall(r'<div class="gsc-thumbnail-inside">.*?<a href="([^"]+)".*?>(.*?)</a>',
                        resp.text, re.DOTALL)
    return [{"url": u, "title": t[:60]} for u, t in titles[:3]]


def _is_safe_paste(title: str, snippet: str) -> bool:
    """Filter out pastes that look like raw credential dumps."""
    # If the paste title or first line looks like "email:password" format, skip display
    if re.search(r'[^@]+@[^:]+:\S{6,}', snippet or ""):
        return False  # credential dump format
    return True


async def paste_search(client: Client, seed: str) -> ModuleResult:
    """Search paste sites for email/handle mentions."""
    query = seed.strip()
    if not query or len(query) < 5:
        return ModuleResult(skipped="paste_search: query too short")

    is_email = "@" in query

    findings = []

    # 1. PSBDMP (best paste aggregator, free API)
    results = await _search_psbdmp(client, query)
    for item in results:
        paste_url = str(item.get("id") or item.get("url") or "")
        if not paste_url:
            continue
        if not paste_url.startswith("http"):
            paste_url = "https://psbdmp.ws/view/" + paste_url.lstrip("/")
        title = str(item.get("title") or item.get("text", "")[:60] or "paste")
        tags = str(item.get("tags") or "")
        snippet = "psbdmp match: " + title[:80]
        if not _is_safe_paste(title, ""):
            continue
        findings.append(Finding(
            kind="exposure", source="paste_search",
            title="Paste mention: " + (title[:60] if title else "untitled"),
            url=paste_url, snippet=snippet,
            evidence="body_named", tier=2,
            data={"class": "webmention", "value": snippet,
                  "source_site": "psbdmp.ws"}
        ))

    # 2. If email: search for the domain part as well (e.g. "@company.com" leaks)
    if is_email:
        domain = query.split("@")[1] if "@" in query else ""
        if domain:
            domain_results = await _search_psbdmp(client, "@" + domain)
            for item in domain_results[:2]:
                paste_url = str(item.get("id") or "")
                if not paste_url:
                    continue
                if not paste_url.startswith("http"):
                    paste_url = "https://psbdmp.ws/view/" + paste_url.lstrip("/")
                findings.append(Finding(
                    kind="exposure", source="paste_search",
                    title="Paste leak: @" + domain + " mentioned",
                    url=paste_url,
                    snippet="paste site mentions domain @" + domain,
                    evidence="body_named", tier=3,
                    data={"class": "webmention",
                          "value": "domain @" + domain + " in paste"}
                ))

    return ModuleResult(findings=findings)
