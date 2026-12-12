"""Social platform deep dorking — per-platform search endpoints for handles and emails.

For a discovered handle (or email local-part as a candidate handle), searches
platform-native or Nitter-style endpoints to find public activity:

  1. Twitter/X via Nitter search — public tweets mentioning the handle
  2. Reddit user search — /search/ endpoint for user profiles
  3. GitHub user search — /search?type=users for email or handle
  4. Pastebin dump search via psbdmp.ws — public paste exposure for email

Passive only: fetch public search/API endpoints, no login.
"""
from __future__ import annotations

import re
from html import unescape
from urllib.parse import quote_plus, urlparse

from ..http import Client
from ..models import Finding, ModuleResult

_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

NITTER_INSTANCES = [
    "https://nitter.privacydev.net",
    "https://nitter.poast.org",
]


async def _nitter_search(client: Client, handle: str) -> list[tuple[str, str]]:
    """Search Nitter for a handle. Returns [(url, snippet)]."""
    for base in NITTER_INSTANCES:
        try:
            resp = await client.get(
                f"{base}/search",
                params={"q": handle, "f": "tweets"},
                headers={"User-Agent": _UA},
            )
            if resp.status_code == 200 and len(resp.text) > 500:
                # Parse tweet URLs from Nitter HTML
                # Pattern: href="/USERNAME/status/..."
                tweet_re = re.compile(r'href="/([A-Za-z0-9_]+)/status/(\d+)"', re.IGNORECASE)
                found = []
                for m in tweet_re.finditer(resp.text):
                    user = m.group(1)
                    status_id = m.group(2)
                    tweet_url = f"https://twitter.com/{user}/status/{status_id}"
                    found.append((tweet_url, f"Tweet by @{user}"))
                return found[:5]
        except Exception:
            continue
    return []


async def _reddit_user_search(client: Client, handle: str) -> list[tuple[str, str]]:
    """Search Reddit for a user. Returns [(url, snippet)]."""
    try:
        resp = await client.get(
            "https://www.reddit.com/search/",
            params={"q": handle, "type": "user"},
            headers={"User-Agent": _UA, "Accept": "text/html"},
        )
        if resp.status_code != 200:
            return []
        # Parse user links: /user/USERNAME
        user_re = re.compile(r'href="/user/([A-Za-z0-9_-]+)/"', re.IGNORECASE)
        found: list[tuple[str, str]] = []
        seen: set[str] = set()
        for m in user_re.finditer(resp.text):
            user = m.group(1)
            if user.lower() in seen:
                continue
            seen.add(user.lower())
            found.append((f"https://www.reddit.com/user/{user}/", f"Reddit user: u/{user}"))
        return found[:5]
    except Exception:
        return []


async def _github_user_search(client: Client, query: str) -> list[tuple[str, str]]:
    """Search GitHub for a user by email or handle. Returns [(url, snippet)]."""
    try:
        resp = await client.get(
            "https://github.com/search",
            params={"q": query, "type": "users"},
            headers={"User-Agent": _UA, "Accept": "text/html"},
        )
        if resp.status_code != 200:
            return []
        # Parse user profile links: /USERNAME (not /orgs, /features, etc.)
        profile_re = re.compile(
            r'href="/([A-Za-z0-9][A-Za-z0-9_-]{0,38})"[^>]*>\s*<img[^>]+class="[^"]*avatar',
            re.IGNORECASE,
        )
        # Fallback: search result user links
        link_re = re.compile(r'<a[^>]+href="/([A-Za-z0-9][A-Za-z0-9_-]{0,38})"[^>]*>\s*@', re.IGNORECASE)
        found: list[tuple[str, str]] = []
        seen: set[str] = set()
        junk = frozenset({"features", "about", "blog", "pricing", "explore", "marketplace", "topics", "login", "signup", "contact"})
        for pat in (profile_re, link_re):
            for m in pat.finditer(resp.text):
                user = m.group(1)
                if user.lower() in seen or user.lower() in junk:
                    continue
                seen.add(user.lower())
                found.append((f"https://github.com/{user}", f"GitHub user: @{user}"))
            if found:
                break
        return found[:5]
    except Exception:
        return []


async def _psbdmp_search(client: Client, email: str) -> list[tuple[str, str]]:
    """Search psbdmp.ws for public paste dumps containing the email. Returns [(url, snippet)]."""
    try:
        resp = await client.get(
            f"https://psbdmp.ws/api/v3/search/{quote_plus(email)}",
            headers={"User-Agent": _UA, "Accept": "application/json"},
        )
        if resp.status_code == 200:
            data = resp.json()
            pastes = data if isinstance(data, list) else data.get("data", [])
            found = []
            for paste in pastes[:5]:
                pid = paste.get("id") or paste.get("key") or ""
                if pid:
                    found.append((
                        f"https://pastebin.com/{pid}",
                        f"Paste mentioning {email}",
                    ))
            return found
    except Exception:
        pass
    return []


async def social_dork_deep(client: Client, seed: str) -> ModuleResult:
    """Social platform deep dorks: Nitter, Reddit search, GitHub search, Pastebin dumps."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="social_dork_deep: no seed")

    is_email = "@" in seed and "." in seed
    if is_email:
        local = seed.split("@")[0].lower()
        handle_candidate = local
        email = seed
    else:
        handle_candidate = seed
        email = seed  # will be used as query string

    findings: list[Finding] = []
    seen_urls: set[str] = set()

    def _add(url: str, snippet: str, platform: str, handle: str, kind: str = "account") -> None:
        if url in seen_urls:
            return
        seen_urls.add(url)
        if kind == "account":
            findings.append(Finding(
                kind="account",
                source="social_dork_deep",
                title=f"Social dork → {platform}: {handle}",
                url=url,
                snippet=snippet,
                evidence="body_named",
                tier=2,
                data={"class": "account", "platform": platform, "value": handle, "url": url},
                emit_lead={"kind": "handle", "value": handle},
            ))
        else:
            findings.append(Finding(
                kind="signal",
                source="social_dork_deep",
                title=f"Paste exposure: {snippet[:60]}",
                url=url,
                snippet=snippet,
                evidence="body_named",
                tier=2,
                data={"field": "history"},
            ))

    # 1. Nitter (Twitter) search for the handle
    nitter_results = await _nitter_search(client, handle_candidate)
    for url, snip in nitter_results:
        m = re.search(r'twitter\.com/([A-Za-z0-9_]+)', url)
        handle = m.group(1) if m else handle_candidate
        _add(url, snip, "twitter", handle)

    # 2. Reddit user search
    reddit_results = await _reddit_user_search(client, handle_candidate)
    for url, snip in reddit_results:
        m = re.search(r'/user/([A-Za-z0-9_-]+)', url)
        handle = m.group(1) if m else handle_candidate
        _add(url, snip, "reddit", handle)

    # 3. GitHub user search (by email or handle)
    gh_results = await _github_user_search(client, email if is_email else handle_candidate)
    for url, snip in gh_results:
        m = re.search(r'github\.com/([A-Za-z0-9_-]+)', url)
        handle = m.group(1) if m else handle_candidate
        _add(url, snip, "github", handle)

    # 4. Pastebin dump search (email only)
    if is_email:
        paste_results = await _psbdmp_search(client, email)
        for url, snip in paste_results:
            _add(url, snip, "pastebin", email, kind="signal")

    if not findings:
        return ModuleResult(error=f"social_dork_deep: no results for {seed[:40]}")
    return ModuleResult(findings=findings)
