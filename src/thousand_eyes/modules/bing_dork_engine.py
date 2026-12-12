"""Bing Search dorking engine — passive HTML scraping for profile/document discovery.

Bing returns standard HTML search results. We build targeted dork queries from an
email seed, fetch the HTML, and parse <cite>, <a class="tilk">, and <h2><a href>
patterns to extract real URLs from results.

5 dork variants from email seed:
  1. site:linkedin.com "{local}" → LinkedIn profiles
  2. site:instagram.com "{local}" → Instagram profiles
  3. "{email}" → pages mentioning the full email address
  4. "{local}" site:github.com OR site:gitlab.com OR site:stackoverflow.com → dev profiles
  5. "{local}" "resume" OR "cv" OR "portfolio" filetype:pdf → document exposure

Passive only: fetch and parse, no login, no form submission.
"""
from __future__ import annotations

import re
from html import unescape
from urllib.parse import quote_plus, urlparse

from ..http import Client
from ..models import Finding, ModuleResult

BING_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

# Social platforms we recognise in search results
SOCIAL_PATTERNS: list[tuple[str, str, str]] = [
    # (url_fragment, platform_name, regex_for_handle)
    ("linkedin.com/in/", "linkedin", r"linkedin\.com/in/([A-Za-z0-9_%-]+)"),
    ("instagram.com/", "instagram", r"instagram\.com/([A-Za-z0-9_.]+)/?$"),
    ("github.com/", "github", r"github\.com/([A-Za-z0-9_-]+)(?:/|$)"),
    ("gitlab.com/", "gitlab", r"gitlab\.com/([A-Za-z0-9_.-]+)(?:/|$)"),
    ("twitter.com/", "twitter", r"twitter\.com/([A-Za-z0-9_]+)(?:/|$)"),
    ("x.com/", "twitter", r"x\.com/([A-Za-z0-9_]+)(?:/|$)"),
    ("stackoverflow.com/users/", "stackoverflow", r"stackoverflow\.com/users/(\d+)"),
    ("reddit.com/u/", "reddit", r"reddit\.com/u/([A-Za-z0-9_-]+)"),
    ("reddit.com/user/", "reddit", r"reddit\.com/user/([A-Za-z0-9_-]+)"),
    ("youtube.com/@", "youtube", r"youtube\.com/@([A-Za-z0-9_.]+)"),
    ("tiktok.com/@", "tiktok", r"tiktok\.com/@([A-Za-z0-9_.]+)"),
    ("pinterest.com/", "pinterest", r"pinterest\.com/([A-Za-z0-9_]+)/?$"),
    ("medium.com/@", "medium", r"medium\.com/@([A-Za-z0-9_.]+)"),
    ("twitch.tv/", "twitch", r"twitch\.tv/([A-Za-z0-9_]+)(?:/|$)"),
]

_JUNK_HANDLES = frozenset({
    "search", "about", "help", "features", "topics", "explore",
    "notifications", "home", "settings", "login", "signup",
})


def _extract_urls_from_bing_html(html: str) -> list[tuple[str, str]]:
    """Parse Bing result HTML. Returns [(url, snippet_text)]."""
    results: list[tuple[str, str]] = []

    # Pattern 1: <cite> tags contain the displayed URL
    cite_re = re.compile(r'<cite[^>]*>(.*?)</cite>', re.DOTALL | re.IGNORECASE)
    # Pattern 2: result links in <h2><a href="...">
    h2_a_re = re.compile(r'<h2[^>]*>\s*<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', re.DOTALL | re.IGNORECASE)
    # Pattern 3: <a class="tilk" href="...">
    tilk_re = re.compile(r'<a[^>]+class="[^"]*tilk[^"]*"[^>]+href="(https?://[^"]+)"', re.IGNORECASE)

    seen: set[str] = set()

    for m in h2_a_re.finditer(html):
        url = unescape(m.group(1)).strip()
        title = re.sub(r'<[^>]+>', '', m.group(2)).strip()
        if url not in seen and "bing.com" not in url and "microsoft.com" not in url:
            seen.add(url)
            results.append((url, title))

    for m in tilk_re.finditer(html):
        url = unescape(m.group(1)).strip()
        if url not in seen and "bing.com" not in url:
            seen.add(url)
            results.append((url, ""))

    return results


def _platform_of_url(url: str) -> tuple[str, str] | None:
    """Return (platform, handle) if url matches a known social platform."""
    for frag, platform, pat in SOCIAL_PATTERNS:
        if frag in url:
            m = re.search(pat, url)
            if m:
                handle = m.group(1).rstrip("/")
                if handle.lower() not in _JUNK_HANDLES and len(handle) > 1:
                    return platform, handle
    return None


async def _run_dork(client: Client, query: str, source: str) -> list[tuple[str, str]]:
    """Fetch one Bing dork and return [(url, snippet)]."""
    try:
        resp = await client.get(
            "https://www.bing.com/search",
            params={"q": query, "count": "10"},
            headers=BING_HEADERS,
        )
        if resp.status_code == 200:
            return _extract_urls_from_bing_html(resp.text)
    except Exception:
        pass
    return []


async def bing_dork_engine(client: Client, seed: str) -> ModuleResult:
    """Bing HTML dorking: 5 email-seed dork variants to discover social/dev profiles and documents."""
    seed = seed.strip()
    if not seed or "@" not in seed:
        return ModuleResult(skipped="bing_dork_engine: requires email seed")

    local, _, domain = seed.partition("@")
    local = local.lower()

    dorks: list[tuple[str, str]] = [
        (f'site:linkedin.com "{local}"', "LinkedIn profile search"),
        (f'site:instagram.com "{local}"', "Instagram profile search"),
        (f'"{seed}"', "Full email mention search"),
        (f'"{local}" site:github.com OR site:gitlab.com OR site:stackoverflow.com', "Dev profile search"),
        (f'"{local}" "resume" OR "cv" OR "portfolio" filetype:pdf', "Document/resume search"),
    ]

    findings: list[Finding] = []
    seen_urls: set[str] = set()
    seen_accounts: set[tuple[str, str]] = set()

    for query, dork_desc in dorks:
        pairs = await _run_dork(client, query, "bing_dork_engine")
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
                    source="bing_dork_engine",
                    title=f"Bing dork → {platform}: {handle}",
                    url=url,
                    snippet=f"Bing dork '{query[:60]}' found {platform} profile",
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
                # Generic web mention
                findings.append(Finding(
                    kind="signal",
                    source="bing_dork_engine",
                    title=f"Bing dork mention: {snippet[:80] or urlparse(url).netloc}",
                    url=url,
                    snippet=f"Bing dork '{query[:60]}' returned: {url[:80]}",
                    evidence="body_named",
                    tier=3,
                    data={"field": "history"},
                ))

    if not findings:
        return ModuleResult(error=f"bing_dork_engine: no results for {seed[:40]}")
    return ModuleResult(findings=findings)
