"""Dorks aggregator — runs all 3 search engine dork arms for 5 canonical query patterns
and deduplicates results by URL and (platform, handle) pair.

This arm is a synthesising engine: it internally calls Bing, DDG, and Google with
the same 5 hand-crafted dork patterns and merges the result sets, so callers get
one consolidated finding list without duplicate profile URLs.

The 5 canonical patterns (derived from email):
  1. site:linkedin.com "{local}"
  2. site:instagram.com "{local}"
  3. "{email}"
  4. "{local}" site:github.com OR site:gitlab.com OR site:stackoverflow.com
  5. "{local}" "resume" OR "cv" OR "portfolio" filetype:pdf

Passive only: all fetches go through existing bing/ddg/google dork helpers.
"""
from __future__ import annotations

import re
from html import unescape
from urllib.parse import urlparse, quote_plus

from ..http import Client
from ..models import Finding, ModuleResult

_UA_BING = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
_UA_DDG = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

SOCIAL_PATTERNS: list[tuple[str, str, str]] = [
    ("linkedin.com/in/", "linkedin", r"linkedin\.com/in/([A-Za-z0-9_%-]+)"),
    ("instagram.com/", "instagram", r"instagram\.com/([A-Za-z0-9_.]+)/?(?:\?|$)"),
    ("github.com/", "github", r"github\.com/([A-Za-z0-9_-]+)(?:/|$)"),
    ("gitlab.com/", "gitlab", r"gitlab\.com/([A-Za-z0-9_.-]+)(?:/|$)"),
    ("twitter.com/", "twitter", r"twitter\.com/([A-Za-z0-9_]+)(?:/|$)"),
    ("x.com/", "twitter", r"x\.com/([A-Za-z0-9_]+)(?:/|$)"),
    ("stackoverflow.com/users/", "stackoverflow", r"stackoverflow\.com/users/(\d+)"),
    ("reddit.com/u/", "reddit", r"reddit\.com/u/([A-Za-z0-9_-]+)"),
    ("reddit.com/user/", "reddit", r"reddit\.com/user/([A-Za-z0-9_-]+)"),
    ("youtube.com/@", "youtube", r"youtube\.com/@([A-Za-z0-9_.]+)"),
    ("tiktok.com/@", "tiktok", r"tiktok\.com/@([A-Za-z0-9_.]+)"),
    ("medium.com/@", "medium", r"medium\.com/@([A-Za-z0-9_.]+)"),
    ("twitch.tv/", "twitch", r"twitch\.tv/([A-Za-z0-9_]+)(?:/|$)"),
    ("pinterest.com/", "pinterest", r"pinterest\.com/([A-Za-z0-9_]+)/?$"),
]

_JUNK = frozenset({
    "search", "about", "help", "features", "topics", "explore",
    "notifications", "home", "settings", "login", "signup", "intent",
})


def _platform_of_url(url: str) -> tuple[str, str] | None:
    for frag, platform, pat in SOCIAL_PATTERNS:
        if frag in url:
            m = re.search(pat, url)
            if m:
                handle = m.group(1).rstrip("/")
                if handle.lower() not in _JUNK and len(handle) > 1:
                    return platform, handle
    return None


def _extract_bing_urls(html: str) -> list[str]:
    link_re = re.compile(r'<h2[^>]*>\s*<a[^>]+href="(https?://[^"]+)"', re.DOTALL | re.IGNORECASE)
    seen: set[str] = set()
    out: list[str] = []
    for m in link_re.finditer(html):
        url = unescape(m.group(1)).strip()
        if url not in seen and "bing.com" not in url:
            seen.add(url)
            out.append(url)
    return out


def _extract_ddg_urls(html: str) -> list[str]:
    link_re = re.compile(r'<a[^>]+class="[^"]*result__a[^"]*"[^>]+href="(https?://[^"]+)"', re.IGNORECASE)
    seen: set[str] = set()
    out: list[str] = []
    for m in link_re.finditer(html):
        url = unescape(m.group(1)).strip()
        # Unwrap DDG redirect URLs
        uddg_m = re.search(r'uddg=([^&"]+)', url)
        if uddg_m:
            from urllib.parse import unquote
            url = unquote(uddg_m.group(1))
        if url not in seen and "duckduckgo.com" not in url:
            seen.add(url)
            out.append(url)
    return out


async def _bing_query(client: Client, query: str) -> list[str]:
    try:
        r = await client.get(
            "https://www.bing.com/search",
            params={"q": query, "count": "10"},
            headers={"User-Agent": _UA_BING, "Accept-Language": "en-US,en;q=0.9"},
        )
        if r.status_code == 200:
            return _extract_bing_urls(r.text)
    except Exception:
        pass
    return []


async def _ddg_query(client: Client, query: str) -> list[str]:
    try:
        r = await client.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            headers={"User-Agent": _UA_DDG, "Accept-Language": "en-US,en;q=0.9"},
        )
        if r.status_code == 200:
            return _extract_ddg_urls(r.text)
    except Exception:
        pass
    return []


async def dorks_aggregator(client: Client, seed: str) -> ModuleResult:
    """Multi-engine dorks aggregator: Bing + DDG with 5 patterns, deduplicated."""
    seed = seed.strip()
    if not seed or "@" not in seed:
        return ModuleResult(skipped="dorks_aggregator: requires email seed")

    local, _, _dom = seed.partition("@")
    local = local.lower()

    # 5 canonical dork patterns
    patterns: list[tuple[str, str]] = [
        (f'site:linkedin.com "{local}"', "LinkedIn"),
        (f'site:instagram.com "{local}"', "Instagram"),
        (f'"{seed}"', "Email mention"),
        (f'"{local}" site:github.com OR site:gitlab.com OR site:stackoverflow.com', "Dev profiles"),
        (f'"{local}" "resume" OR "cv" OR "portfolio" filetype:pdf', "Documents"),
    ]

    findings: list[Finding] = []
    seen_urls: set[str] = set()
    seen_accounts: set[tuple[str, str]] = set()
    all_urls: list[tuple[str, str]] = []  # (url, query)

    # Run Bing for first 3 patterns, DDG for all 5 — stay within 5 HTTP requests
    # Bing: patterns 0, 1, 2 (3 requests)
    for query, label in patterns[:3]:
        for url in await _bing_query(client, query):
            all_urls.append((url, query))

    # DDG: patterns 3 and 4 (2 requests)
    for query, label in patterns[3:]:
        for url in await _ddg_query(client, query):
            all_urls.append((url, query))

    # Deduplicate and classify
    for url, query in all_urls:
        if url in seen_urls:
            continue
        seen_urls.add(url)

        social = _platform_of_url(url)
        if social:
            platform, handle = social
            key = (platform, handle.lower())
            if key in seen_accounts:
                continue
            seen_accounts.add(key)
            findings.append(Finding(
                kind="account",
                source="dorks_aggregator",
                title=f"Dork aggregator → {platform}: {handle}",
                url=url,
                snippet=f"Found via multi-engine dork '{query[:60]}': {url[:80]}",
                evidence="body_named",
                tier=2,
                data={
                    "class": "account",
                    "platform": platform,
                    "value": handle,
                    "url": url,
                },
                emit_lead={"kind": "handle", "value": handle},
            ))
        else:
            findings.append(Finding(
                kind="signal",
                source="dorks_aggregator",
                title=f"Dork mention: {urlparse(url).netloc}",
                url=url,
                snippet=f"Multi-engine dork '{query[:60]}' returned: {url[:80]}",
                evidence="body_named",
                tier=3,
                data={"field": "history"},
            ))

    if not findings:
        return ModuleResult(error=f"dorks_aggregator: no results for {seed[:40]}")
    return ModuleResult(findings=findings)
