"""DuckDuckGo HTML dorking — passive scraping of DDG HTML search results.

DDG HTML endpoint: https://html.duckduckgo.com/html/?q={encoded_query}
Parses <a class="result__a" href="..."> for result URLs
and <a class="result__snippet"> for snippet text.

4 DDG dork variants from email seed:
  1. "{email}" → pages mentioning the full email
  2. site:linkedin.com OR site:github.com "{local}" → dev/professional presence
  3. "{local}" profile → general profile search
  4. "{local}" intext:"{local}" → pages whose body names the handle

Passive only: fetch and parse, no authentication.
"""
from __future__ import annotations

import re
from html import unescape
from urllib.parse import urlparse

from ..http import Client
from ..models import Finding, ModuleResult

DDG_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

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

_JUNK_HANDLES = frozenset({
    "search", "about", "help", "features", "topics", "explore",
    "notifications", "home", "settings", "login", "signup", "intent",
})


def _parse_ddg_html(html: str) -> list[tuple[str, str]]:
    """Parse DDG HTML results page. Returns [(url, snippet)]."""
    results: list[tuple[str, str]] = []
    seen: set[str] = set()

    # Result links: <a class="result__a" href="...">
    link_re = re.compile(
        r'<a[^>]+class="[^"]*result__a[^"]*"[^>]+href="(https?://[^"]+)"',
        re.IGNORECASE,
    )
    # Snippets: <a class="result__snippet">...</a>
    snip_re = re.compile(
        r'<a[^>]+class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</a>',
        re.DOTALL | re.IGNORECASE,
    )

    snippets = [re.sub(r'<[^>]+>', '', s.group(1)).strip() for s in snip_re.finditer(html)]

    for i, m in enumerate(link_re.finditer(html)):
        url = unescape(m.group(1)).strip()
        # DDG sometimes wraps URLs in /l/?kh=-1&uddg=... - decode the real URL
        uddg_m = re.search(r'uddg=([^&"]+)', url)
        if uddg_m:
            from urllib.parse import unquote
            url = unquote(uddg_m.group(1))
        if url in seen or "duckduckgo.com" in url:
            continue
        seen.add(url)
        snippet = snippets[i] if i < len(snippets) else ""
        results.append((url, snippet))

    return results


def _platform_of_url(url: str) -> tuple[str, str] | None:
    for frag, platform, pat in SOCIAL_PATTERNS:
        if frag in url:
            m = re.search(pat, url)
            if m:
                handle = m.group(1).rstrip("/")
                if handle.lower() not in _JUNK_HANDLES and len(handle) > 1:
                    return platform, handle
    return None


async def _fetch_ddg(client: Client, query: str) -> list[tuple[str, str]]:
    try:
        resp = await client.get(
            "https://html.duckduckgo.com/html/",
            params={"q": query},
            headers=DDG_HEADERS,
        )
        if resp.status_code == 200:
            return _parse_ddg_html(resp.text)
    except Exception:
        pass
    return []


async def duckduckgo_dork(client: Client, seed: str) -> ModuleResult:
    """DuckDuckGo HTML dorking: 4 dork variants to find social profiles and email mentions."""
    seed = seed.strip()
    if not seed or "@" not in seed:
        return ModuleResult(skipped="duckduckgo_dork: requires email seed")

    local, _, domain_part = seed.partition("@")
    local = local.lower()

    dorks: list[tuple[str, str]] = [
        (f'"{seed}"', "Full email mention"),
        (f'site:linkedin.com OR site:github.com "{local}"', "Dev/professional profiles"),
        (f'"{local}" profile', "Generic profile search"),
        (f'"{local}" intext:"{local}"', "Page content mentions"),
    ]

    findings: list[Finding] = []
    seen_urls: set[str] = set()
    seen_accounts: set[tuple[str, str]] = set()

    for query, dork_desc in dorks:
        pairs = await _fetch_ddg(client, query)
        for url, snippet in pairs:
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
                    source="duckduckgo_dork",
                    title=f"DDG dork → {platform}: {handle}",
                    url=url,
                    snippet=f"DDG dork '{query[:60]}' found {platform} profile: {url[:80]}",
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
                    source="duckduckgo_dork",
                    title=f"DDG mention: {snippet[:80] or urlparse(url).netloc}",
                    url=url,
                    snippet=f"DDG dork '{query[:60]}' returned: {url[:80]}",
                    evidence="body_named",
                    tier=3,
                    data={"field": "history"},
                ))

    if not findings:
        return ModuleResult(error=f"duckduckgo_dork: no results for {seed[:40]}")
    return ModuleResult(findings=findings)
