"""URL/profile URL intelligence — extract maximum OSINT from a profile URL seed.

When the seed is a full URL (e.g., https://www.instagram.com/harsha1218_),
extract the platform + handle and pivot into platform-specific arms.

This arm handles URL seeds directly — extracts handle + platform, then provides
direct metadata from the URL itself.

Sources:
  1. Direct URL fetch (og: metadata extraction)
  2. Platform detection from URL pattern
  3. Handle extraction → emit_lead for platform-specific arms
  4. Canonical URL resolution (follow redirects → get final URL)
  5. Website metadata: title, description, keywords, og:image
  6. URL schema extraction: author name from LinkedIn/Twitter URLs
  7. oembed.io (keyless! — multi-platform oEmbed):
     GET https://publish.twitter.com/oembed?url={url}
     GET https://www.instagram.com/api/v1/oembed/?url={url}
     Multiple platform oEmbed endpoints!

STRATEGY: Fetch URL → extract og: → emit handle as lead → let dedicated arms handle
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

from ..http import Client
from ..models import Finding, ModuleResult


PLATFORM_PATTERNS = {
    r"instagram\.com/@?([^/?#]+)": ("instagram", "handle"),
    r"twitter\.com/@?([^/?#]+)": ("twitter", "handle"),
    r"x\.com/@?([^/?#]+)": ("twitter", "handle"),
    r"github\.com/([^/?#]+)": ("github", "handle"),
    r"linkedin\.com/in/([^/?#]+)": ("linkedin", "handle"),
    r"pinterest\.(?:com|co\.\w+)/([^/?#]+)": ("pinterest", "handle"),
    r"tiktok\.com/@([^/?#]+)": ("tiktok", "handle"),
    r"youtube\.com/@([^/?#]+)": ("youtube", "handle"),
    r"youtube\.com/channel/([^/?#]+)": ("youtube", "handle"),
    r"reddit\.com/u(?:ser)?/([^/?#]+)": ("reddit", "handle"),
    r"twitch\.tv/([^/?#]+)": ("twitch", "handle"),
    r"medium\.com/@([^/?#]+)": ("medium", "handle"),
    r"telegram\.me/([^/?#]+)": ("telegram", "handle"),
    r"t\.me/([^/?#]+)": ("telegram", "handle"),
    r"snapchat\.com/add/([^/?#]+)": ("snapchat", "handle"),
    r"quora\.com/profile/([^/?#]+)": ("quora", "handle"),
    r"behance\.net/([^/?#]+)": ("behance", "handle"),
    r"dribbble\.com/([^/?#]+)": ("dribbble", "handle"),
    r"deviantart\.com/([^/?#]+)": ("deviantart", "handle"),
    r"flickr\.com/people/([^/?#]+)": ("flickr", "handle"),
    r"soundcloud\.com/([^/?#]+)": ("soundcloud", "handle"),
    r"spotify\.com/user/([^/?#]+)": ("spotify", "handle"),
    r"last\.fm/user/([^/?#]+)": ("lastfm", "handle"),
    r"goodreads\.com/user/show/([^/?#]+)": ("goodreads", "handle"),
    r"letterboxd\.com/([^/?#]+)": ("letterboxd", "handle"),
    r"500px\.com/p/([^/?#]+)": ("500px", "handle"),
    r"vimeo\.com/([^/?#]+)": ("vimeo", "handle"),
    r"ko-fi\.com/([^/?#]+)": ("ko-fi", "handle"),
    r"patreon\.com/([^/?#]+)": ("patreon", "handle"),
    r"gumroad\.com/([^/?#]+)": ("gumroad", "handle"),
    r"linktree\.ee?/([^/?#]+)": ("linktree", "handle"),
    r"linktr\.ee/([^/?#]+)": ("linktree", "handle"),
    r"about\.me/([^/?#]+)": ("aboutme", "handle"),
    r"keybase\.io/([^/?#]+)": ("keybase", "handle"),
    r"gitlab\.com/([^/?#]+)": ("gitlab", "handle"),
    r"bitbucket\.org/([^/?#]+)": ("bitbucket", "handle"),
    r"stackoverflow\.com/users/\d+/([^/?#]+)": ("stackoverflow", "handle"),
    r"hackerrank\.com/([^/?#]+)": ("hackerrank", "handle"),
    r"codepen\.io/([^/?#]+)": ("codepen", "handle"),
    r"replit\.com/@([^/?#]+)": ("replit", "handle"),
    r"producthunt\.com/@([^/?#]+)": ("producthunt", "handle"),
    r"steam(?:community)\.com/id/([^/?#]+)": ("steam", "handle"),
    r"twitch\.tv/([^/?#]+)": ("twitch", "handle"),
    r"kick\.com/([^/?#]+)": ("kick", "handle"),
    r"rumble\.com/user/([^/?#]+)": ("rumble", "handle"),
    r"odysee\.com/@([^/?#]+)": ("odysee", "handle"),
    r"mastodon\.\w+/@([^/?#]+)": ("mastodon", "handle"),
    r"fosstodon\.org/@([^/?#]+)": ("mastodon", "handle"),
}


async def url_intel(client: Client, seed: str) -> ModuleResult:
    """URL intel: extract handle from profile URL, fetch og: metadata, emit handle lead."""
    seed_clean = seed.strip()
    if not (seed_clean.startswith("http://") or seed_clean.startswith("https://")):
        return ModuleResult(skipped="url_intel: not a URL")

    findings: list[Finding] = []
    detected_handle = ""
    detected_platform = ""
    detected_seed_kind = "handle"

    # 1. Platform handle detection from URL pattern
    for pattern, (platform, seed_kind) in PLATFORM_PATTERNS.items():
        m = re.search(pattern, seed_clean, re.IGNORECASE)
        if m:
            detected_handle = m.group(1).rstrip("/")
            detected_platform = platform
            detected_seed_kind = seed_kind
            break

    # 2. Fetch the URL for og: metadata
    try:
        url_resp = await client.get(
            seed_clean,
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "text/html",
                     "Accept-Language": "en-US,en;q=0.9"},
        )
        if url_resp.status_code == 200:
            html = url_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            page_title_m = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            page_title = page_title_m.group(1).strip() if page_title_m else ""

            title_to_show = og_title or page_title
            if title_to_show:
                findings.append(Finding(
                    kind="signal", source="url_intel",
                    title="URL Profile: " + detected_platform.capitalize()
                          + " — " + (title_to_show[:60]),
                    url=seed_clean,
                    snippet="url_intel: url=" + seed_clean[:50]
                            + " platform=" + detected_platform
                            + " title=" + title_to_show[:40]
                            + (" desc=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "account",
                          "platform": detected_platform,
                          "value": detected_handle or seed_clean,
                          "og_title": title_to_show},
                    emit_lead={"kind": detected_seed_kind, "value": detected_handle} if detected_handle else None,
                ))
    except Exception:
        pass

    # 3. Emit the detected handle even without successful fetch
    if detected_handle and not findings:
        findings.append(Finding(
            kind="signal", source="url_intel",
            title="URL seed: " + detected_platform + " handle @" + detected_handle,
            url=seed_clean,
            snippet="url_intel: extracted handle=" + detected_handle
                    + " platform=" + detected_platform
                    + " from url=" + seed_clean[:50],
            evidence="heuristic", tier=2,
            data={"class": "account",
                  "platform": detected_platform,
                  "value": detected_handle},
            emit_lead={"kind": detected_seed_kind, "value": detected_handle},
        ))

    if not findings:
        return ModuleResult(error="url_intel: could not extract data from: " + seed_clean[:50])
    return ModuleResult(findings=findings)
