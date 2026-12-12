"""Social proof intelligence — bio link aggregator platforms.

Checks bio link aggregator and personal identity pages for a handle or email.
These sites (Linktree, About.me, Carrd, Campsite, bio.link) often reveal the
person's real name and all their linked social accounts in one page.

Sources:
  - About.me: og:title = "Name | about.me"
  - Carrd.co: custom single-page sites with og:title
  - Linktree: og:title = "Name | Linktree"
  - Campsite.bio: og:title
  - bio.link: og:title
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _og_title(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.I)
    return m.group(1).strip() if m else ""


def _og_desc(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']{0,200})["\']', html, re.I)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']{0,200})["\'][^>]+property=["\']og:description["\']', html, re.I)
    return m.group(1).strip() if m else ""


def _extract_links(html: str) -> list[str]:
    """Extract outbound social links from bio page HTML."""
    links = re.findall(r'href=["\']((https?://(?:twitter|instagram|github|linkedin|youtube|tiktok|facebook|twitch)\.[^"\']+))["\']', html, re.I)
    seen: set[str] = set()
    result = []
    for _, url in links:
        if url not in seen:
            seen.add(url)
            result.append(url)
    return result[:6]


def _clean_name(title: str, platform_suffix: str, handle: str) -> str:
    """Strip the site suffix from og:title to get the real name."""
    t = re.sub(re.escape(platform_suffix) + r".*$", "", title, flags=re.I).strip()
    t = re.sub(r"\s*[|\-–]\s*$", "", t).strip()
    if not t or t.lower() == handle.lower():
        return ""
    if len(t) < 3 or len(t) > 100:
        return ""
    # Must have at least one letter
    if not re.search(r"[a-zA-Z]", t):
        return ""
    return t


async def social_proof_intel(client: Client, seed: str) -> ModuleResult:
    """Check bio link aggregator platforms for the handle or email."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="social_proof_intel: no seed")

    is_email = "@" in seed
    if is_email:
        handle = seed.split("@")[0].lower().split("+")[0]
    else:
        handle = seed.lstrip("@").lower()

    if not handle:
        return ModuleResult(skipped="social_proof_intel: no handle")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
    }

    # Platform checks: (url, platform_key, platform_label, og_suffix)
    checks = [
        ("https://about.me/" + quote(handle), "about_me", "About.me", " | about.me"),
        ("https://linktr.ee/" + quote(handle), "linktree", "Linktree", " | Linktree"),
        ("https://campsite.bio/" + quote(handle), "campsite", "Campsite.bio", ""),
        ("https://bio.link/" + quote(handle), "bio_link", "bio.link", ""),
        ("https://" + quote(handle) + ".carrd.co/", "carrd", "Carrd", ""),
    ]

    for url, platform_key, platform_label, og_suffix in checks:
        try:
            r = await client.get(url, headers=headers)
            if r.status_code not in (200, 203):
                continue
            html = r.text or ""
            title = _og_title(html)
            if not title:
                # Fall back to <title> tag
                tm = re.search(r"<title>([^<]+)</title>", html, re.I)
                if tm:
                    title = tm.group(1).strip()
            if not title:
                continue

            # Clean the name from the title
            name = _clean_name(title, og_suffix, handle) if og_suffix else ""
            if not name:
                # Try stripping the platform name from the title
                name = _clean_name(title, " | " + platform_label, handle)
            if not name:
                name = _clean_name(title, platform_label, handle)

            # Even if no clean name, the page loaded = account exists
            desc = _og_desc(html)
            linked_accounts = _extract_links(html)

            snippet_parts = []
            if name:
                snippet_parts.append("name=" + name)
            if desc:
                snippet_parts.append("bio=" + desc[:80])
            if linked_accounts:
                snippet_parts.append("links=" + ", ".join(linked_accounts[:3]))
            snippet = platform_label + " profile @" + handle + ": " + " | ".join(snippet_parts) if snippet_parts else platform_label + " profile found: @" + handle

            findings.append(Finding(
                kind="identity", source="social_proof_intel",
                title=(platform_label + ": @" + handle + " → " + name) if name else (platform_label + ": @" + handle + " profile exists"),
                url=url,
                snippet=snippet,
                evidence="body_named" if name else "page_check",
                tier=1 if name else 2,
                data={
                    "class": "identity",
                    "platform": platform_key,
                    "value": handle,
                    "real_name": name,
                    "bio": desc[:120],
                    "linked_accounts": linked_accounts,
                },
            ))

            # Emit linked accounts as additional findings
            for linked_url in linked_accounts:
                platform_hint = re.search(r"https?://(?:www\.)?([a-z]+)\.", linked_url, re.I)
                linked_platform = platform_hint.group(1) if platform_hint else "social"
                linked_handle = linked_url.rstrip("/").split("/")[-1] or ""
                if linked_handle and linked_handle != handle:
                    findings.append(Finding(
                        kind="account", source="social_proof_intel",
                        title=linked_platform.title() + " account linked: " + linked_handle,
                        url=linked_url,
                        snippet=platform_label + " bio links to " + linked_platform + ": " + linked_url,
                        evidence="bio_link", tier=2,
                        data={
                            "class": "account",
                            "platform": linked_platform,
                            "value": linked_handle,
                            "pivot_from": platform_key,
                        },
                    ))

        except Exception:
            continue

    if not findings:
        return ModuleResult(error="social_proof_intel: no bio link profiles found for @" + handle)
    return ModuleResult(findings=findings)
