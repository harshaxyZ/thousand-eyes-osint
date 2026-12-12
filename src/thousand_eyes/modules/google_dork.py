"""Google Search dorking — passive scraping of google.com/search HTML results.

Google aggressively blocks bots. We use browser-like headers, limit to 3 queries
per run to avoid 429s, and parse <div class="g"> → <a href> patterns.

3 Google dork variants from email seed:
  1. "{email}" -site:haveibeenpwned.com → public mentions of the email address
  2. site:linkedin.com/in "{local}" → LinkedIn profile discovery
  3. "{local}" "about me" OR "portfolio" OR "resume" → personal pages

Passive only: fetch and parse, no authentication.
"""
from __future__ import annotations

import re
from html import unescape
from urllib.parse import urlparse

from ..http import Client
from ..models import Finding, ModuleResult

GOOGLE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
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
]

_JUNK_HANDLES = frozenset({
    "search", "about", "help", "features", "topics", "explore",
    "notifications", "home", "settings", "login", "signup", "intent",
})


def _parse_google_html(html: str) -> list[tuple[str, str]]:
    """Parse Google results HTML. Returns [(url, title)]."""
    results: list[tuple[str, str]] = []
    seen: set[str] = set()

    # Pattern 1: standard result links in <div class="g"> → <a href="...">
    link_re = re.compile(r'<a href="(https?://[^"#&]+)"[^>]*>\s*<h3', re.IGNORECASE)
    # Pattern 2: broader — any <a href="https://..."> whose text has an <h3>
    h3_re = re.compile(r'<a href="(https?://[^"#&]+)"[^>]*>[^<]*<h3', re.IGNORECASE | re.DOTALL)

    for m in link_re.finditer(html):
        url = unescape(m.group(1)).strip()
        if url not in seen and "google.com" not in url and "googleusercontent" not in url:
            seen.add(url)
            results.append((url, ""))

    if not results:
        # Fallback: any cited URL in search results
        for m in h3_re.finditer(html):
            url = unescape(m.group(1)).strip()
            if url not in seen and "google.com" not in url:
                seen.add(url)
                results.append((url, ""))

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


async def _fetch_google(client: Client, query: str) -> list[tuple[str, str]]:
    try:
        resp = await client.get(
            "https://www.google.com/search",
            params={"q": query, "num": "10"},
            headers=GOOGLE_HEADERS,
        )
        if resp.status_code == 200:
            return _parse_google_html(resp.text)
    except Exception:
        pass
    return []


async def google_dork(client: Client, seed: str) -> ModuleResult:
    """Google HTML dorking: 3 dork variants (rate-limited) for email/profile discovery."""
    seed = seed.strip()
    if not seed or "@" not in seed:
        return ModuleResult(skipped="google_dork: requires email seed")

    local, _, domain_part = seed.partition("@")
    local = local.lower()

    dorks: list[tuple[str, str]] = [
        (f'"{seed}" -site:haveibeenpwned.com', "Public email mentions"),
        (f'site:linkedin.com/in "{local}"', "LinkedIn profiles"),
        (f'"{local}" "about me" OR "portfolio" OR "resume"', "Personal pages"),
    ]

    findings: list[Finding] = []
    seen_urls: set[str] = set()
    seen_accounts: set[tuple[str, str]] = set()

    for query, dork_desc in dorks:
        pairs = await _fetch_google(client, query)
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
                    source="google_dork",
                    title=f"Google dork → {platform}: {handle}",
                    url=url,
                    snippet=f"Google dork '{query[:60]}' found {platform} profile: {url[:80]}",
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
                    source="google_dork",
                    title=f"Google mention: {urlparse(url).netloc}",
                    url=url,
                    snippet=f"Google dork '{query[:60]}' returned: {url[:80]}",
                    evidence="body_named",
                    tier=3,
                    data={"field": "history"},
                ))

    if not findings:
        return ModuleResult(error=f"google_dork: no results for {seed[:40]}")
    return ModuleResult(findings=findings)
