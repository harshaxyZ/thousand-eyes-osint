from __future__ import annotations
import re

from ..http import Client
from ..models import Finding, ModuleResult

_NOT_FOUND_PATTERNS = re.compile(
    r'(page not found|404|user not found|this account doesn|doesn\'t exist|no user|profile not found)',
    re.IGNORECASE,
)

_PLATFORMS = [
    ("Twitter/X", "https://twitter.com/{handle}"),
    ("Instagram", "https://www.instagram.com/{handle}/"),
    ("TikTok", "https://www.tiktok.com/@{handle}"),
    ("YouTube", "https://www.youtube.com/@{handle}"),
    ("Reddit", "https://www.reddit.com/user/{handle}"),
    ("GitHub", "https://github.com/{handle}"),
    ("LinkedIn", "https://www.linkedin.com/in/{handle}"),
    ("Pinterest", "https://www.pinterest.com/{handle}"),
    ("Medium", "https://medium.com/@{handle}"),
    ("Dev.to", "https://dev.to/{handle}"),
    ("Hashnode", "https://hashnode.com/@{handle}"),
    ("Product Hunt", "https://www.producthunt.com/@{handle}"),
    ("Twitch", "https://www.twitch.tv/{handle}"),
    ("Kick", "https://kick.com/{handle}"),
    ("SoundCloud", "https://soundcloud.com/{handle}"),
    ("Vimeo", "https://vimeo.com/{handle}"),
    ("Flickr", "https://www.flickr.com/photos/{handle}"),
    ("500px", "https://500px.com/p/{handle}"),
    ("Bandcamp", "https://{handle}.bandcamp.com"),
    ("Tumblr", "https://{handle}.tumblr.com"),
]


def _og_title(html: str) -> str:
    m = re.search(r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']', html, re.IGNORECASE)
    if not m:
        m = re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']', html, re.IGNORECASE)
    return m.group(1).strip() if m else ""


async def social_graph_account_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="social_graph_account_intel: no handle")
    findings: list[Finding] = []

    # Check top 6 platforms to stay under time budget
    for platform_name, url_tpl in _PLATFORMS[:6]:
        url = url_tpl.replace("{handle}", handle)
        try:
            r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if r is None:
                continue
            if r.status_code == 404:
                continue
            if r.status_code == 200:
                html = r.text if hasattr(r, "text") else ""
                title = _og_title(html)
                if title and _NOT_FOUND_PATTERNS.search(title):
                    continue
                display = title or f"@{handle}"
                findings.append(Finding(
                    kind="account",
                    source="social_graph_account_intel",
                    title=f"ACCOUNT: {platform_name} — {url}",
                    url=url,
                    snippet=f"@{handle} exists on {platform_name}: {display}",
                    evidence="page_check",
                    tier=2,
                    data={"class": "account", "platform": platform_name.lower(), "handle": handle, "display": display},
                ))
        except Exception:
            continue

    if not findings:
        return ModuleResult(error=f"social_graph_account_intel: no accounts found for @{handle}")
    return ModuleResult(findings=findings)
