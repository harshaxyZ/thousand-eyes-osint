"""Scrapling-based stealth fetcher for sites that block plain httpx.

Usage: `await stealth_get(url)` returns (status_code, text, bytes) or raises.
Falls back to plain httpx when Scrapling is unavailable.

Hard limit: at most MAX_BROWSER_FETCHES per run (browser is slow).
Only used when plain fetch returns 403/429/JS-shell.
"""

from __future__ import annotations

import asyncio
from typing import Tuple

MAX_BROWSER_FETCHES = 5
_browser_count = 0

# Sites that reliably block httpx — go straight to stealth
_KNOWN_HARD_SITES = {
    "chess.com",
    "codeberg.org",
    "namemc.com",
    "steamcommunity.com",
}


def _needs_stealth(url: str, status: int, body: str) -> bool:
    """True when the response looks like a bot-block."""
    from urllib.parse import urlsplit
    host = (urlsplit(url).hostname or "").lower().lstrip("www.")
    if host in _KNOWN_HARD_SITES:
        return True
    if status in (403, 429, 503):
        return True
    if status == 200 and len(body) < 500:
        lower = body.lower()
        if any(x in lower for x in ("just a moment", "enable javascript", "cf-browser-verification",
                                     "access denied", "bot check", "ddos-guard")):
            return True
    return False


async def stealth_get(url: str, timeout: float = 20.0) -> Tuple[int, str, bytes]:
    """Fetch url. Returns (status, text, raw_bytes).

    Tries plain httpx first; upgrades to Scrapling StealthyFetcher on bot-blocks.
    """
    global _browser_count

    # --- plain fetch first ---
    try:
        import httpx
        async with httpx.AsyncClient(
            follow_redirects=True, timeout=timeout,
            headers={"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)"},
        ) as c:
            r = await c.get(url)
            if not _needs_stealth(url, r.status_code, r.text):
                return r.status_code, r.text, r.content
            plain_status, plain_text, plain_bytes = r.status_code, r.text, r.content
    except Exception as exc:
        plain_status, plain_text, plain_bytes = 0, "", b""

    # --- Scrapling stealth ---
    if _browser_count >= MAX_BROWSER_FETCHES:
        return plain_status, plain_text, plain_bytes

    try:
        from scrapling import StealthyFetcher
        _browser_count += 1
        fetcher = StealthyFetcher(auto_match=False)
        # StealthyFetcher is sync; run in executor
        loop = asyncio.get_event_loop()
        page = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: fetcher.fetch(url, headless=True,
                                                              network_idle=True,
                                                              timeout=int(timeout * 1000))),
            timeout=timeout + 5,
        )
        if page and page.status == 200:
            text = page.get_all_text(ignore_tags=("script", "style"))
            raw = (page.html_content or "").encode("utf-8", errors="replace")
            return 200, text, raw
    except Exception:
        pass

    return plain_status, plain_text, plain_bytes


def reset_counter() -> None:
    global _browser_count
    _browser_count = 0
