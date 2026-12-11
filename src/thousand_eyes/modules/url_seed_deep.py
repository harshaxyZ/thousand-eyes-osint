"""URL seed deep analysis â€” extract every identity signal from a profile URL.

When someone gives a full profile URL like:
  https://www.instagram.com/harsha1218_
  https://in.pinterest.com/mxcckie/?invite_code=...
  https://twitter.com/handle
  https://github.com/handle
  https://linkedin.com/in/handle
  https://t.me/handle
  https://www.tiktok.com/@handle
  https://www.youtube.com/@handle
  https://www.reddit.com/u/handle
  https://www.facebook.com/handle
  https://www.twitch.tv/handle
  https://bsky.app/profile/handle
  https://mastodon.social/@handle
  https://keybase.io/handle

This arm:
1. Parses the URL to extract platform + handle
2. Fetches the profile page for immediate data
3. Emits the extracted handle as a lead for deeper analysis

This is the ENTRY POINT for URL seeds!

Pinterest special case:
  https://in.pinterest.com/mxcckie/?invite_code=88eab...&sender=...
  Handle = "mxcckie"
  invite_code and sender are invite params (irrelevant to identity)

Also handles:
  - Short URLs (bit.ly, t.co) â†’ follow redirect â†’ parse
  - Keybase proofs (keybase.io/{handle}) â†’ emit handle
  - About.me profiles
  - Linktree (linktr.ee/{handle})
  - Carrd.co sites
  - Beacons.ai
"""
from __future__ import annotations

import re
from urllib.parse import urlparse, parse_qs

from ..http import Client
from ..models import Finding, ModuleResult


PLATFORM_PATTERNS: list[tuple[str, str, str]] = [
    # (domain pattern, path pattern, platform name)
    # Path pattern uses named group "handle"
    (r"github\.com", r"^/(?P<handle>[A-Za-z0-9_-]{1,39})/?$", "github"),
    (r"twitter\.com|x\.com", r"^/(?P<handle>[A-Za-z0-9_]{1,20})/?$", "twitter"),
    (r"instagram\.com", r"^/(?P<handle>[A-Za-z0-9_.]{1,30})/?$", "instagram"),
    (r"(?:in\.|www\.)?pinterest\.[a-z]+", r"^/(?P<handle>[A-Za-z0-9_.]{1,30})/?", "pinterest"),
    (r"linkedin\.com", r"^/in/(?P<handle>[A-Za-z0-9_-]{3,40})/?$", "linkedin"),
    (r"t\.me", r"^/(?P<handle>[A-Za-z0-9_]{3,32})/?$", "telegram"),
    (r"(?:www\.)?tiktok\.com", r"^/@?(?P<handle>[A-Za-z0-9_.]{2,24})/?$", "tiktok"),
    (r"(?:www\.)?youtube\.com", r"^/@?(?P<handle>[A-Za-z0-9_.@-]{2,50})/?$", "youtube"),
    (r"(?:www\.)?reddit\.com", r"^/(?:u|user)/(?P<handle>[A-Za-z0-9_-]{3,20})/?$", "reddit"),
    (r"(?:www\.)?facebook\.com", r"^/(?P<handle>[A-Za-z0-9_.]{3,50})/?$", "facebook"),
    (r"(?:www\.)?twitch\.tv", r"^/(?P<handle>[A-Za-z0-9_]{4,25})/?$", "twitch"),
    (r"bsky\.app", r"^/profile/(?P<handle>[A-Za-z0-9._:@-]{3,60})/?$", "bluesky"),
    (r"mastodon\.[a-z]+", r"^/@?(?P<handle>[A-Za-z0-9_]{3,30})/?$", "mastodon"),
    (r"keybase\.io", r"^/(?P<handle>[A-Za-z0-9_]{2,16})/?$", "keybase"),
    (r"(?:www\.)?npmjs\.com", r"^/~(?P<handle>[A-Za-z0-9._-]{1,214})/?$", "npm"),
    (r"pypi\.org", r"^/user/(?P<handle>[A-Za-z0-9._-]{1,100})/?$", "pypi"),
    (r"about\.me", r"^/(?P<handle>[A-Za-z0-9_.-]{2,30})/?$", "aboutme"),
    (r"linktr\.ee", r"^/(?P<handle>[A-Za-z0-9_.-]{2,30})/?$", "linktree"),
    (r"(?:www\.)?medium\.com", r"^/@?(?P<handle>[A-Za-z0-9_.-]{2,30})/?$", "medium"),
    (r"(?:www\.)?dev\.to", r"^/(?P<handle>[A-Za-z0-9_]{2,30})/?$", "devto"),
    (r"(?:www\.)?gitlab\.com", r"^/(?P<handle>[A-Za-z0-9_.-]{2,255})/?$", "gitlab"),
    (r"(?:www\.)?stackoverflow\.com", r"^/users/(?P<handle>\d+/[A-Za-z0-9_-]+)/?$", "stackoverflow"),
    (r"(?:www\.)?quora\.com", r"^/profile/(?P<handle>[A-Za-z0-9_-]{2,100})/?$", "quora"),
    (r"(?:www\.)?producthunt\.com", r"^/@(?P<handle>[A-Za-z0-9_-]{2,30})/?$", "producthunt"),
    (r"substack\.com", r"^/@?(?P<handle>[A-Za-z0-9_-]{2,30})/?$", "substack"),
    (r"(?:www\.)?patreon\.com", r"^/(?P<handle>[A-Za-z0-9_]{2,30})/?$", "patreon"),
    (r"(?:www\.)?ko-fi\.com", r"^/(?P<handle>[A-Za-z0-9_]{2,30})/?$", "kofi"),
    (r"(?:www\.)?gumroad\.com", r"^$|^/l/", "gumroad"),  # domain-based: {handle}.gumroad.com
    (r"leetcode\.com", r"^/u/(?P<handle>[A-Za-z0-9_-]{2,25})/?$", "leetcode"),
    (r"codeforces\.com", r"^/profile/(?P<handle>[A-Za-z0-9_.-]{2,24})/?$", "codeforces"),
    (r"(?:www\.)?hackerrank\.com", r"^/(?P<handle>[A-Za-z0-9_]{2,30})/?$", "hackerrank"),
    (r"(?:www\.)?codepen\.io", r"^/(?P<handle>[A-Za-z0-9_-]{2,30})/?$", "codepen"),
    (r"replit\.com", r"^/@(?P<handle>[A-Za-z0-9_-]{2,30})/?$", "replit"),
    (r"huggingface\.co", r"^/(?P<handle>[A-Za-z0-9_-]{2,96})/?$", "huggingface"),
    (r"(?:www\.)?flickr\.com", r"^/people/(?P<handle>[A-Za-z0-9@_-]{2,50})/?$", "flickr"),
    (r"(?:www\.)?vimeo\.com", r"^/(?P<handle>[A-Za-z0-9_-]{2,60})/?$", "vimeo"),
    (r"(?:www\.)?twitch\.tv", r"^/(?P<handle>[A-Za-z0-9_]{4,25})/?$", "twitch"),
    (r"strava\.com", r"^/athletes/(?P<handle>\d+)/?$", "strava"),
    (r"(?:www\.)?steamcommunity\.com", r"^/id/(?P<handle>[A-Za-z0-9_]{2,32})/?$", "steam"),
    (r"(?:www\.)?last\.fm", r"^/user/(?P<handle>[A-Za-z0-9_]{2,15})/?$", "lastfm"),
    (r"(?:www\.)?spotify\.com", r"^/user/(?P<handle>[A-Za-z0-9_.-]{2,30})/?$", "spotify"),
    (r"(?:www\.)?goodreads\.com", r"^/user/show/(?P<handle>\d+)/?", "goodreads"),
]


def _extract_handle_from_url(url: str) -> tuple[str, str] | None:
    """Return (platform, handle) from URL, or None if unrecognized."""
    try:
        parsed = urlparse(url)
        netloc = parsed.netloc.lstrip("www.")
        path = parsed.path.rstrip("/") or "/"

        for domain_pat, path_pat, platform in PLATFORM_PATTERNS:
            if re.search(domain_pat, netloc, re.IGNORECASE):
                m = re.match(path_pat, path)
                if m:
                    # Try named group
                    try:
                        handle = m.group("handle")
                    except IndexError:
                        handle = ""

                    # For gumroad: extract from subdomain
                    if platform == "gumroad" and not handle:
                        sub_m = re.match(r'^([A-Za-z0-9_-]+)\.gumroad\.com$', netloc)
                        if sub_m:
                            handle = sub_m.group(1)
                        else:
                            continue

                    if handle:
                        # Pinterest: strip query params already done by urlparse
                        return (platform, handle)
        return None
    except Exception:
        return None


async def url_seed_deep(client: Client, seed: str) -> ModuleResult:
    """URL seed analysis: extract platform + handle from any profile URL."""
    url = seed.strip()
    if not url.startswith("http"):
        return ModuleResult(skipped="url_seed_deep: not a URL")

    findings: list[Finding] = []

    # First try to follow short URLs
    if any(d in url for d in ("bit.ly", "t.co", "ow.ly", "tinyurl.com", "tiny.cc")):
        try:
            resp = await client.get(url, follow_redirects=True)
            url = str(resp.url)
        except Exception:
            pass

    result = _extract_handle_from_url(url)
    if result:
        platform, handle = result

        findings.append(Finding(
            kind="identity", source="url_seed_deep",
            title="URL â†’ " + platform + " @" + handle,
            url=url,
            snippet="Extracted: platform=" + platform + " handle=" + handle + " from URL",
            evidence="inferred", tier=1,
            data={"class": "account", "platform": platform, "value": handle},
            emit_lead={"kind": "handle", "value": handle},
        ))

        # Try to fetch the profile page for immediate metadata
        try:
            page_resp = await client.get(
                url,
                headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
                follow_redirects=True,
            )
            if page_resp.status_code == 200:
                html = page_resp.text

                # og:title
                og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{2,100})"',
                                       html, re.IGNORECASE)
                if not og_title_m:
                    og_title_m = re.search(r'<meta[^>]+content="([^"]{2,100})"[^>]+property="og:title"',
                                           html, re.IGNORECASE)

                # og:description
                og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{2,200})"',
                                      html, re.IGNORECASE)

                if og_title_m:
                    title = og_title_m.group(1).strip()
                    desc = og_desc_m.group(1).strip() if og_desc_m else ""

                    # Try to extract real name from title (usually "Name (@handle)")
                    name_m = re.match(r'^([^(@\n]+?)(?:\s*[@(â€¢Â·|â€”-])', title)
                    if name_m:
                        name = name_m.group(1).strip()
                        if len(name) > 2 and name.lower() not in (handle.lower(),
                                                                    platform.lower()):
                            findings.append(Finding(
                                kind="identity", source="url_seed_deep",
                                title=platform + " real name: " + name,
                                url=url,
                                snippet="og:title: " + title[:80],
                                evidence="profile_page", tier=1,
                                data={"class": "name", "value": name},
                            ))

                    # Extract bio emails
                    emails = re.findall(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', desc)
                    for email in emails[:1]:
                        if "noreply" not in email and "example" not in email:
                            findings.append(Finding(
                                kind="identity", source="url_seed_deep",
                                title=platform + " bio email: " + email,
                                url=url,
                                snippet="Profile description contains: " + email,
                                evidence="profile_page", tier=1,
                                data={"class": "email", "value": email},
                                emit_lead={"kind": "email", "value": email},
                            ))
        except Exception:
            pass
    else:
        # Unrecognized URL â€” still try to fetch og:title
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            page_resp = await client.get(
                url,
                headers={"User-Agent": "Mozilla/5.0"},
                follow_redirects=True,
            )
            if page_resp.status_code == 200:
                html = page_resp.text
                og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{2,100})"',
                                       html, re.IGNORECASE)
                if og_title_m:
                    title = og_title_m.group(1).strip()
                    findings.append(Finding(
                        kind="signal", source="url_seed_deep",
                        title="URL (" + domain + "): " + title[:60],
                        url=url,
                        snippet="og:title: " + title,
                        evidence="profile_page", tier=2,
                        data={"class": "url", "value": url},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="url_seed_deep: could not extract identity from: " + url[:60])
    return ModuleResult(findings=findings)
