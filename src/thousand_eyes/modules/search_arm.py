"""Web search + dorking - keyless, via Brave's HTML SERP.

Measured 2026-11-14 from this sandbox:
  duckduckgo.com/html  -> 302 (interstitial, 138B)
  search.brave.com     -> 200, 205KB, 38 occurrences of the control string, real result anchors
  www.startpage.com    -> 200 but 0 occurrences of the control string (generic page)
  www.bing.com         -> 200 but unrelated results (adult spam for a username query)
  lite/html.duckduckgo -> 202
  www.mojeek.com       -> 403

So Brave is the only keyless engine that actually answers the query, and every result is
relevance-gated: a hit is only a mention if the result itself carries the seed.
"""

from __future__ import annotations

import os
import re
import time
from urllib.parse import urlparse, parse_qs, unquote

from ..http import Client, describe
from ..models import Finding, ModuleResult

BRAVE = "https://search.brave.com/search"
GATE = os.environ.get("TE_NO_SEARCH") != "1"

# Shared 429 cooldown: once Brave refuses, stop hammering for a while so one
# rate-limit cannot burn every search arm in the run. The token is process-local;
# arms call `serp_backoff()` before spending a query.
_COOLDOWN_UNTIL = 0.0
RETRY_SLEEP = float(os.environ.get("TE_RETRY_SLEEP", "2.0"))
COOLDOWN_SECONDS = float(os.environ.get("TE_SEARCH_COOLDOWN", "30.0"))


async def serp_get(client: Client, q: str, timeout: float = 25.0):
    """One Brave query with bounded retries + a shared cooldown.

    Returns the httpx Response on success, or None when the SERP refused (429,
    5xx, short body) and retries were exhausted. Callers treat None as "search
    unavailable", NOT as "no results" - the distinction the dossier needs.
    """
    import asyncio
    global _COOLDOWN_UNTIL
    if _COOLDOWN_UNTIL > time.monotonic():
        return None
    last = None
    for attempt in range(2):
        try:
            resp = await client.get(BRAVE, params={"q": q}, cache=False, timeout=timeout)
        except Exception:
            return None
        if resp.status_code == 200 and len(resp.text or "") >= 3000:
            return resp
        if resp.status_code == 429:
            _COOLDOWN_UNTIL = time.monotonic() + COOLDOWN_SECONDS
            return None
        last = resp
        await asyncio.sleep(RETRY_SLEEP * (attempt + 1))
    return last
# attribute order varies between Brave's components, so match the href alone and
# filter hosts separately (a strict combined pattern silently dropped real rows).
ANCHOR = re.compile(r'<a[^>]*href="(https?://[^"]+)"[^>]*>', re.I)
DIVTITLE = re.compile(r'<div class="title[^"]*">(.*?)</div>', re.S)
SKIP_HOSTS = ("search.brave.com", "brave.com")


def _ddgs_sync(q: str, max_results: int = 8):
    """ddgs (DuckDuckGo HTML, keyless) - the measured-working fallback from this
    box. Returns None on transport failure (engine unavailable), [] on a clean
    empty answer (a real negative). The distinction the dossier needs.

    One retry on timeout: measured behavior is that quoted dork queries work
    but intermittently time out, and a second attempt usually lands - still
    None if both fail, so 'unavailable' never becomes a silent 'no results'."""
    from ddgs import DDGS
    for attempt in (1, 2):
        try:
            return DDGS().text(q, max_results=max_results) or []
        except Exception:
            if attempt == 2:
                return None
    return None


async def serp_rows(client: Client, q: str, timeout: float = 25.0):
    """One query -> normalized rows [(url, title, blob)] across engines.

    Tries Brave's HTML SERP first; when it refuses (429/5xx/short body) or
    parses to nothing, falls back to ddgs. Returns (rows, available):
    available=False means NO engine answered - the caller must report
    'search unavailable', never 'no results'."""
    resp = await serp_get(client, q, timeout)
    if resp is not None and resp.status_code == 200 and len(resp.text or "") >= 3000:
        body = resp.text
        titles = [_clean(t)[:140] for t in
                  re.findall(r'<div class="title[^"]*">(.*?)</div>', body, re.S)]
        rows = []
        for i, raw in enumerate(ANCHOR.findall(body)[:20]):
            u = _unwrap(raw)
            host = urlparse(u).netloc.lower()
            if not host or any(s in host for s in SKIP_HOSTS):
                continue
            title = titles[i] if i < len(titles) else ""
            rows.append((u, title, title + " " + u))
        if rows:
            return rows, True
    import asyncio
    try:
        # bounded: a hung DDG call must not stall a whole run (or the contract
        # test that calls every module with one seed)
        res = await asyncio.wait_for(asyncio.to_thread(_ddgs_sync, q), timeout=15.0)
    except asyncio.TimeoutError:
        return [], False
    if res is None:
        return [], False
    rows = []
    for x in res:
        u = str(x.get("href") or "")
        title = str(x.get("title") or "").strip()
        if not u:
            continue
        rows.append((u, title, title + " " + u))
    return rows, True


def _clean(t: str) -> str:
    return re.sub(r"<[^>]+>", "", t).replace("&amp;", "&").replace("&#x27;", "'").strip()


def _unwrap(url: str) -> str:
    """Brave sometimes wraps outbound links in a redirect; recover the target."""
    try:
        p = urlparse(url)
        if "brave.com" in p.netloc and p.query:
            q = parse_qs(p.query)
            for key in ("url", "u", "target"):
                if key in q:
                    return unquote(q[key][0])
    except Exception:
        pass
    return url


async def brave(client: Client, seed: str) -> ModuleResult:
    if not GATE:
        return ModuleResult(skipped="search: disabled by TE_NO_SEARCH=1")
    try:
        resp = await client.get(BRAVE, params={"q": '"' + seed + '"'}, cache=False, timeout=25.0)
    except Exception as exc:
        return ModuleResult(error="brave: " + describe(exc))
    if resp.status_code == 429:
        return ModuleResult(error="brave: HTTP 429 rate limited - search unavailable from this IP, "
                                  "needs cooldown or a self-hosted SearXNG (not a negative)")
    if resp.status_code != 200:
        return ModuleResult(error="brave: HTTP " + str(resp.status_code))
    body = resp.text
    if not body or len(body) < 5000:
        return ModuleResult(error="brave: short response (" + str(len(body or "")) + " bytes)")

    titles = [_clean(t)[:110] for t in DIVTITLE.findall(body)]
    urls, seen = [], set()
    for raw in ANCHOR.findall(body):
        u = _unwrap(raw)
        host = urlparse(u).netloc.lower()
        if not host or any(s in host for s in SKIP_HOSTS):
            continue
        # drop site furniture: assets, trackers, single-letter paths
        path = urlparse(u).path or "/"
        if re.search(r"\.(png|jpe?g|svg|css|js|ico|woff2?)$", path, re.I):
            continue
        if path.count("/") <= 1 and len(path) <= 2:
            continue
        if u in seen:
            continue
        seen.add(u)
        urls.append(u)

    needle = seed.lower().lstrip("@")
    out: list[Finding] = []
    for i, u in enumerate(urls[:20]):
        title = titles[i] if i < len(titles) else urlparse(u).netloc
        blob = (title + " " + u).lower()
        if len(needle) >= 4 and needle not in blob:
            continue  # not about the subject
        out.append(Finding(kind="exposure", source="brave", title="mention: " + title,
                           url=u, snippet="Brave result for the exact-phrase query",
                           tier=3, data={"class": "webmention", "engine": "brave"}))
        if len(out) >= 10:
            break

    if urls and not out:
        return ModuleResult(error="brave: " + str(len(urls)) + " result links, 0 carried the seed - "
                                  "query not honoured, not a negative")
    return ModuleResult(findings=out, checked=max(1, len(urls)))


DORKS = [
    'site:pastebin.com "{s}"',
    'site:rentry.co "{s}"',
    'filetype:pdf "{s}"',
    'filetype:xls "{s}"',
    'inurl:profile "{s}"',
    '"{s}" email',
    '"{s}" resume',
]


async def brave_dorks(client: Client, seed: str) -> ModuleResult:
    if not GATE:
        return ModuleResult(skipped="search: disabled by TE_NO_SEARCH=1")
    if _COOLDOWN_UNTIL > time.monotonic():
        return ModuleResult(error="brave_dorks: search backend is in a 429 cooldown - dorking "
                                  "unavailable this run, not a negative")
    out: list[Finding] = []
    checked = 0
    needle = seed.lower().lstrip("@")
    for dork in DORKS:
        q = dork.format(s=seed)
        rows, avail = await serp_rows(client, q)
        if not avail:
            # One dead SERP means the backend is refusing, not that this dork found
            # nothing: retrying the remaining dorks burned the module's whole timeout
            # on a live run ("brave_dorks: timed out after 15s").
            break
        checked += 1
        for u, title, blob in rows[:10]:
            host = urlparse(u).netloc.lower()
            if not host:
                continue
            # relevance gate: a dork "hit" is only a mention if the result itself
            # carries the seed - otherwise it is engine furniture, not a finding
            if needle not in blob.lower():
                continue
            out.append(Finding(kind="exposure", source="brave_dorks",
                               title="dork hit: " + host[:40], url=u,
                               snippet=q, tier=3, data={"class": "dork", "dork": dork}))
    if not checked:
        return ModuleResult(error="brave_dorks: the search backend refused the first dork "
                                  "(429 or blocked) - dorking unavailable this run, not a negative")
    return ModuleResult(findings=out, checked=checked)
