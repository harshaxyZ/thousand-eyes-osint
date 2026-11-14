"""Ambient arm - archives, dark-web index, web search, dorks.

Search is the one place this tool refuses to fake: without a SearXNG
instance it reports skipped with the reason, never 'nothing found'.
"""

from __future__ import annotations

import os
import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def wayback(client: Client, seed: str) -> ModuleResult:
    target = seed.split("@")[-1] if "@" in seed else seed
    url = "https://archive.org/wayback/available"
    try:
        data = await client.get_json(url, params={"url": target})
    except Exception as exc:
        return ModuleResult(error="wayback: " + describe(exc))
    snap = ((data or {}).get("archived_snapshots") or {}).get("closest") or {}
    if not snap.get("url"):
        return ModuleResult()
    return ModuleResult(findings=[Finding(kind="exposure", source="wayback",
                                          title="archived snapshot of " + target, url=snap.get("url"),
                                          snippet="timestamp=" + str(snap.get("timestamp")), tier=3,
                                          data={"class": "archive"})])


_ONION = re.compile(r'<li class="result">.*?<h4><a href="([^"]+)"[^>]*>(.*?)</a>', re.S)


async def ahmia(client: Client, seed: str) -> ModuleResult:
    url = "https://ahmia.fi/search/"
    try:
        body = await client.get_text(url, params={"q": '"' + seed + '"'})
    except Exception as exc:
        return ModuleResult(error="ahmia: " + describe(exc))
    # A real result page has result rows. A blocked/limited page does not, and
    # reporting that as "no dark-web mentions" would be a fabricated negative.
    if 'class="result"' not in body and "search-results" not in body:
        return ModuleResult(error="ahmia: served a non-result page (" + str(len(body)) +
                                  " bytes, no result markers) - blocked or rate limited, not a negative")
    hits = _ONION.findall(body)
    out = []
    for href, title in hits[:10]:
        clean = re.sub(r"<[^>]+>", "", title).strip()[:90]
        out.append(Finding(kind="exposure", source="ahmia", title="dark-web mention: " + clean,
                           url="https://ahmia.fi/search/?q=" + seed,
                           snippet="indexed onion matches the selector: " + clean, tier=3,
                           data={"class": "darkweb"}))
    return ModuleResult(findings=out, checked=max(1, len(hits)))


def _searx_base() -> str:
    return os.environ.get("TE_SEARX_URL", "").rstrip("/")


async def searx(client: Client, seed: str) -> ModuleResult:
    base = _searx_base()
    if not base:
        return ModuleResult(skipped="searx: set TE_SEARX_URL to a SearXNG instance (public instances serve HTML, not JSON)")
    try:
        data = await client.get_json(base + "/search", params={"q": '"' + seed + '"', "format": "json"})
    except Exception as exc:
        return ModuleResult(error="searx: " + describe(exc))
    results = (data or {}).get("results") or []
    return ModuleResult(findings=[
        Finding(kind="exposure", source="searx", title=str(r.get("title"))[:110], url=str(r.get("url")),
                snippet=str(r.get("content"))[:200] or "search result", tier=3,
                data={"class": "webmention", "engine": r.get("engine")}) for r in results[:15]],
        checked=max(1, len(results)))


DORKS = ['site:pastebin.com "{}"', 'site:rentry.co "{}"', 'filetype:pdf "{}"',
         'filetype:doc "{}"', 'filetype:sql "{}"', 'inurl:profile "{}"', '"{}" resume']


async def dorks(client: Client, seed: str) -> ModuleResult:
    base = _searx_base()
    if not base:
        return ModuleResult(skipped="dorks: needs TE_SEARX_URL - dorking without a search backend would be a lie")
    out = []
    checked = 0
    for dork in DORKS:
        q = dork.format(seed)
        try:
            data = await client.get_json(base + "/search", params={"q": q, "format": "json"})
        except Exception:
            continue
        checked += 1
        for r in ((data or {}).get("results") or [])[:4]:
            out.append(Finding(kind="exposure", source="dorks", title="dork hit: " + str(r.get("title"))[:90],
                               url=str(r.get("url")), snippet=q, tier=3,
                               data={"class": "dork", "dork": dork}))
    return ModuleResult(findings=out, checked=max(checked, 1))
