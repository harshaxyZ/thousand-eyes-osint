"""Dark web mention intel — email keyed search across public dark-web indexes.

Checks three public, Tor-free surfaces:
  1. Ahmia.fi — the leading public dark-web search index (no Tor required)
  2. IntelX phonebook — the public selector/phonebook search endpoint
  3. DuckDuckGo Pastebin dork — public paste site surface exposure

No API keys required. All sources are public indexes, not raw onion content.
"""

from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def _ahmia_email(client: Client, email: str) -> list[dict]:
    """Search Ahmia for email mentions. Try JSON header first, fall back to HTML parse."""
    encoded = quote(email, safe="")
    url = "https://ahmia.fi/search/"
    # Try with Accept: application/json — some versions return JSON
    try:
        resp = await client.get(url, params={"q": email},
                                headers={"Accept": "application/json"})
        if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("application/json"):
            data = resp.json()
            if isinstance(data, list):
                return [{"title": str(r.get("title") or "")[:80],
                         "url": str(r.get("url") or r.get("onion") or "")} for r in data[:5]]
            if isinstance(data, dict):
                results = data.get("results") or data.get("hits") or []
                return [{"title": str(r.get("title") or "")[:80],
                         "url": str(r.get("url") or "")} for r in results[:5]]
    except Exception:
        pass
    # Fall back: HTML parse for <li class="result">
    try:
        resp = await client.get(url, params={"q": email},
                                headers={"User-Agent": "Mozilla/5.0"})
    except Exception:
        return []
    if resp.status_code != 200:
        return []
    body = resp.text
    # Confirm we got a real results page
    if 'class="result"' not in body and "search-results" not in body:
        return []
    # Extract result items: <li class="result">...<h4>title</h4>...<a href="...">
    hits = []
    for block in re.findall(r'<li[^>]+class="result"[^>]*>(.*?)</li>', body, re.DOTALL):
        title_m = re.search(r'<h4[^>]*>(.*?)</h4>', block, re.DOTALL)
        url_m = re.search(r'<a\s+href="([^"]+)"', block)
        title = re.sub(r'<[^>]+>', '', title_m.group(1) if title_m else "")[:80].strip()
        link = url_m.group(1) if url_m else ""
        if link or title:
            hits.append({"title": title or "dark-web result", "url": link})
        if len(hits) >= 5:
            break
    return hits


async def _intelx_phonebook(client: Client, email: str) -> list[dict]:
    """IntelX phonebook — public selector search, no API key for basic metadata."""
    url = "https://2.intelx.io/phonebook/search"
    params = {
        "term": email,
        "maxresults": "3",
        "media": "0",
        "timeout": "5",
        "datefrom": "",
        "dateto": "",
        "sort": "2",
        "terminate": "",
    }
    try:
        resp = await client.get(url, params=params,
                                headers={"User-Agent": "Mozilla/5.0"})
    except Exception:
        return []
    if resp.status_code not in (200, 201, 202):
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    selectors = data.get("selectors") or []
    if not isinstance(selectors, list):
        return []
    results = []
    for sel in selectors[:8]:
        if isinstance(sel, dict):
            stype = str(sel.get("selectortype") or sel.get("type") or "")
            value = str(sel.get("selector") or sel.get("value") or "")
            source = str(sel.get("bucket") or sel.get("source") or "intelx")
            if value:
                results.append({"stype": stype, "value": value, "source": source})
    return results


async def _duckduckgo_pastebin_dork(client: Client, email: str) -> list[str]:
    """DuckDuckGo HTML search for email mentions on pastebin.com."""
    encoded = quote(f'site:pastebin.com "{email}"')
    url = "https://html.duckduckgo.com/html/"
    try:
        resp = await client.get(url, params={"q": f'site:pastebin.com "{email}"'},
                                headers={
                                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                                                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                                                  "Chrome/120.0.0.0 Safari/537.36",
                                    "Accept-Language": "en-US,en;q=0.9",
                                })
    except Exception:
        return []
    if resp.status_code != 200:
        return []
    # Parse <a class="result__a" href="...">
    paste_urls = re.findall(r'<a[^>]+class="result__a"[^>]*href="([^"]*pastebin\.com[^"]*)"',
                            resp.text)
    if not paste_urls:
        # Also try bare href extraction for pastebin links
        paste_urls = re.findall(r'href="(https?://pastebin\.com/[a-zA-Z0-9]+)"', resp.text)
    return list(dict.fromkeys(paste_urls))[:5]  # deduplicate, keep order, max 5


async def darkweb_mention_intel(client: Client, seed: str) -> ModuleResult:
    """Check public dark-web indexes for email exposure."""
    email = seed.strip()
    if "@" not in email:
        return ModuleResult(skipped="darkweb_mention_intel: needs an email address")
    if len(email) < 6:
        return ModuleResult(skipped="darkweb_mention_intel: seed too short")

    findings: list[Finding] = []

    # 1. Ahmia dark-web index
    ahmia_hits = await _ahmia_email(client, email)
    for hit in ahmia_hits:
        title = hit.get("title") or "dark-web page"
        link = hit.get("url") or "https://ahmia.fi/search/?q=" + quote(email, safe="")
        findings.append(Finding(
            kind="breach",
            source="darkweb_mention_intel",
            title="Dark web mention: " + title[:60],
            url=link if link.startswith("http") else "https://ahmia.fi/search/?q=" + quote(email, safe=""),
            snippet="ahmia.fi index: email found in dark-web page title/content",
            evidence="email_keyed",
            tier=1,
            data={"class": "darkweb", "breach": "ahmia_index", "value": title[:80]},
        ))

    # 2. IntelX phonebook selectors
    intelx_hits = await _intelx_phonebook(client, email)
    if intelx_hits:
        # Count and summarise — don't show raw selector values
        source_names = list(dict.fromkeys(h["source"] for h in intelx_hits if h.get("source")))
        count = len(intelx_hits)
        snippet = f"IntelX phonebook: {count} selector(s) found; sources: {', '.join(source_names[:4])}"
        findings.append(Finding(
            kind="breach",
            source="darkweb_mention_intel",
            title=f"IntelX: {count} record(s) indexed for this email",
            url="https://intelx.io/",
            snippet=snippet,
            evidence="email_keyed",
            tier=1,
            data={"class": "darkweb", "breach": "intelx_phonebook",
                  "value": f"{count} selectors", "count": count},
        ))

    # 3. DuckDuckGo Pastebin dork
    paste_urls = await _duckduckgo_pastebin_dork(client, email)
    for purl in paste_urls:
        findings.append(Finding(
            kind="breach",
            source="darkweb_mention_intel",
            title="Pastebin exposure: " + purl.split("/")[-1],
            url=purl,
            snippet=f"DuckDuckGo dork: email found on pastebin.com paste",
            evidence="email_keyed",
            tier=1,
            data={"class": "paste", "breach": "pastebin_dork", "value": purl},
        ))

    return ModuleResult(findings=findings, checked=max(1, len(ahmia_hits) + len(intelx_hits) + len(paste_urls)))
