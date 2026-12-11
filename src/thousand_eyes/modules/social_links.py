"""Social link pivot — extract and follow all social links from a profile URL.

When we find a website or blog URL for someone, the page often contains
social media links in the footer or header:
  - Twitter/X: /twitter.com/, /x.com/
  - LinkedIn: /linkedin.com/in/
  - GitHub: /github.com/
  - Instagram: /instagram.com/
  - YouTube: /youtube.com/
  - Facebook: /facebook.com/
  - TikTok: /tiktok.com/
  - Discord invite links
  - Email addresses (mailto: or plaintext)

This arm fetches the page at the domain seed and extracts all social links,
then emits them as handle leads for the wildfire graph.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

from ..http import Client, describe
from ..models import Finding, ModuleResult


class _LinkParser(HTMLParser):
    """Extract href values from anchor tags."""
    def __init__(self):
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in ("a", "link"):
            href = dict(attrs).get("href") or ""
            if href:
                self.links.append(href)


# Platform patterns: (regex, platform_name, extract_group)
_SOCIAL_PATTERNS = [
    (r"(?:twitter\.com|x\.com)/(@?[\w.]+)(?:/|$)", "twitter", 1),
    (r"linkedin\.com/in/([\w-]+)(?:/|$)", "linkedin", 1),
    (r"github\.com/([\w.-]+)(?:/|$)", "github", 1),
    (r"instagram\.com/([\w.]+)(?:/|$)", "instagram", 1),
    (r"youtube\.com/(?:@|user/|channel/)?([\w-]+)(?:/|$)", "youtube", 1),
    (r"facebook\.com/([\w.]+)(?:/|$)", "facebook", 1),
    (r"tiktok\.com/@([\w.]+)(?:/|$)", "tiktok", 1),
    (r"mastodon\.social/@([\w.]+)(?:/|$)", "mastodon", 1),
    (r"bsky\.app/profile/([\w.-]+)(?:/|$)", "bluesky", 1),
    (r"twitch\.tv/([\w]+)(?:/|$)", "twitch", 1),
    (r"reddit\.com/u(?:ser)?/([\w-]+)(?:/|$)", "reddit", 1),
    (r"t\.me/([\w]+)(?:/|$)", "telegram", 1),
    (r"discord(?:\.gg|app\.com/invite)/(\w+)", "discord", 1),
    (r"steam(?:community)?\.com/id/([\w-]+)(?:/|$)", "steam", 1),
    (r"substack\.com/(?:@)?([\w-]+)(?:/|$)", "substack", 1),
]

_EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")


async def social_links(client: Client, seed: str) -> ModuleResult:
    """Fetch a website and extract all social links."""
    # Accept domain or URL
    if not seed.startswith("http"):
        url = "https://" + seed.lstrip("@")
    else:
        url = seed.strip()

    parsed = urlparse(url)
    if not parsed.netloc:
        return ModuleResult(skipped="social_links: invalid URL " + url[:40])

    base_domain = parsed.netloc.lower()
    findings: list[Finding] = []

    try:
        resp = await client.get(url, timeout=8.0, follow_redirects=True)
        if resp.status_code not in (200, 301, 302):
            return ModuleResult(error="social_links: HTTP " + str(resp.status_code) + " for " + url[:60])
        text = resp.text[:60000]  # limit parse to first 60KB
    except Exception as exc:
        return ModuleResult(error="social_links: " + describe(exc))

    # Parse all links
    parser = _LinkParser()
    parser.feed(text)

    # Deduplicate normalized links
    seen_platforms: set[str] = set()
    emails_found: set[str] = set()

    all_links = parser.links + re.findall(r"https?://[^\s\"'<>]+", text)

    for link in all_links:
        link = link.strip()
        for pattern, platform, group in _SOCIAL_PATTERNS:
            m = re.search(pattern, link, re.IGNORECASE)
            if m:
                handle = m.group(group).lstrip("@")
                # Skip if it's the site's own domain
                if handle.lower() in base_domain:
                    continue
                key = platform + ":" + handle.lower()
                if key in seen_platforms:
                    continue
                seen_platforms.add(key)

                full_link = link if link.startswith("http") else urljoin(url, link)
                findings.append(Finding(
                    kind="signal", source="social_links",
                    title="Social link: " + platform + "/@" + handle,
                    url=full_link[:200],
                    snippet="Found on " + base_domain + ": " + platform + " → " + handle,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": platform, "value": handle,
                          "emit_lead": {"kind": "handle", "value": handle}},
                ))
                break

    # Email addresses in page source
    for email in _EMAIL_PATTERN.findall(text):
        email = email.lower()
        if email in emails_found:
            continue
        # Skip common noreply/support emails
        if any(x in email for x in ("noreply", "no-reply", "support@", "info@",
                                     "contact@", "admin@", "webmaster@")):
            continue
        emails_found.add(email)
        findings.append(Finding(
            kind="identity", source="social_links",
            title="Email on page: " + email,
            url=url,
            snippet="Email found in page source of " + base_domain + ": " + email,
            evidence="profile_page", tier=2,
            data={"class": "email", "value": email,
                  "emit_lead": {"kind": "email", "value": email}},
        ))

    if not findings:
        return ModuleResult(error="social_links: no social links found on " + base_domain)
    return ModuleResult(findings=findings)
