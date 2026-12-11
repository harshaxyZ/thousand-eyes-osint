"""URL seed handler — parse any social profile URL into handle + platform.

When a user pastes a full URL like:
  https://www.instagram.com/harsha1218_
  https://in.pinterest.com/mxcckie/?invite_code=...
  https://twitter.com/elonmusk
  https://www.linkedin.com/in/bill-gates/
  https://github.com/torvalds
  https://www.reddit.com/user/spez
  https://www.tiktok.com/@charlidamelio
  https://www.youtube.com/@mkbhd
  https://t.me/durov
  https://medium.com/@handle
  https://www.facebook.com/zuckerberg
  https://www.twitch.tv/shroud
  https://soundcloud.com/handle
  https://open.spotify.com/user/{id}
  https://bsky.app/profile/handle.bsky.social

This arm:
  1. Parses the URL to extract platform + handle
  2. Fetches the actual profile page to extract real identity data
  3. Returns name, bio, links, etc. with platform context

This is the GATEWAY arm for URL seeds — it fires first on any URL input
and both extracts data directly AND seeds the graph with the handle so
all other handle arms fire on the right platform.

Also handles:
  - Pinterest with invite codes (strip query params)
  - LinkedIn vanity URLs (profile/in/{slug})
  - YouTube @handle format (new) vs /channel/UC... (old)
  - Facebook pages vs profiles
  - Patreon creator pages
  - Substack newsletters ({name}.substack.com)
"""
from __future__ import annotations

import re
from urllib.parse import urlparse, urlsplit

from ..http import Client, describe
from ..models import Finding, ModuleResult


# Mapping: (hostname_pattern, path_pattern) → (platform_name, handle_extractor)
_PLATFORM_PATTERNS = [
    # Instagram
    ("instagram.com", r'^/([^/?#]{1,50})/?$', "instagram"),
    # Twitter/X
    ("twitter.com", r'^/([^/?#]{1,50})/?$', "twitter"),
    ("x.com", r'^/([^/?#]{1,50})/?$', "twitter"),
    # Pinterest
    ("pinterest.com", r'^/([^/?#]{1,80})/?', "pinterest"),
    ("in.pinterest.com", r'^/([^/?#]{1,80})/?', "pinterest"),
    # LinkedIn
    ("linkedin.com", r'^/in/([^/?#]{1,80})/?$', "linkedin"),
    # GitHub
    ("github.com", r'^/([^/?#]{1,50})/?$', "github"),
    # Reddit
    ("reddit.com", r'^/(?:user|u)/([^/?#]{1,50})/?$', "reddit"),
    # TikTok
    ("tiktok.com", r'^/@([^/?#]{1,50})/?$', "tiktok"),
    # YouTube
    ("youtube.com", r'^/@([^/?#]{1,80})/?$', "youtube"),
    ("youtube.com", r'^/channel/([A-Za-z0-9_-]{10,40})/?$', "youtube"),
    ("youtube.com", r'^/c/([^/?#]{1,80})/?$', "youtube"),
    # Telegram
    ("t.me", r'^/([^/?#]{1,80})/?$', "telegram"),
    # Medium
    ("medium.com", r'^/@([^/?#]{1,80})/?$', "medium"),
    # Twitch
    ("twitch.tv", r'^/([^/?#]{1,50})/?$', "twitch"),
    # Bluesky
    ("bsky.app", r'^/profile/([^/?#]{3,80})/?$', "bluesky"),
    # Substack
    ("substack.com", r'^$', "substack"),
    # Facebook
    ("facebook.com", r'^/([^/?#]{1,80})/?$', "facebook"),
    # Mastodon (various instances)
    # @handle@instance format handled separately
    # Spotify
    ("open.spotify.com", r'^/user/([^/?#]{1,80})/?$', "spotify"),
    # SoundCloud
    ("soundcloud.com", r'^/([^/?#]{1,80})/?$', "soundcloud"),
    # GitLab
    ("gitlab.com", r'^/([^/?#]{1,80})/?$', "gitlab"),
    # Keybase
    ("keybase.io", r'^/([^/?#]{1,80})/?$', "keybase"),
    # Patreon
    ("patreon.com", r'^/([^/?#]{1,80})/?$', "patreon"),
    # DeviantArt
    ("deviantart.com", r'^/([^/?#]{1,80})/?$', "deviantart"),
    # Behance
    ("behance.net", r'^/([^/?#]{1,80})/?$', "behance"),
    # Dribbble
    ("dribbble.com", r'^/([^/?#]{1,80})/?$', "dribbble"),
    # Figma
    ("figma.com", r'^/@([^/?#]{1,80})/?$', "figma"),
    # Linktree
    ("linktr.ee", r'^/([^/?#]{1,80})/?$', "linktree"),
    # ArtStation
    ("artstation.com", r'^/([^/?#]{1,80})/?$', "artstation"),
    # Replit
    ("replit.com", r'^/@([^/?#]{1,80})/?$', "replit"),
    # Hugging Face
    ("huggingface.co", r'^/([^/?#]{1,80})/?$', "huggingface"),
    # Roblox
    ("roblox.com", r'^/users/\d+/profile/?$', "roblox"),
    # Steam
    ("steamcommunity.com", r'^/id/([^/?#]{1,80})/?$', "steam"),
    ("steamcommunity.com", r'^/profiles/(\d{17})/?$', "steam"),
]


def _parse_platform_url(url: str) -> tuple[str, str]:
    """Return (handle, platform) or ('', '') if not recognized."""
    try:
        parsed = urlsplit(url.strip())
        host = (parsed.hostname or "").lower()
        if host.startswith("www."):
            host = host[4:]
        path = parsed.path or "/"

        # Substack subdomain: {name}.substack.com
        if host.endswith(".substack.com"):
            subdomain = host.replace(".substack.com", "")
            if subdomain and subdomain not in ("www", "app"):
                return subdomain, "substack"

        # Mastodon instance: @handle@instance
        if host not in ("twitter.com", "x.com", "facebook.com", "instagram.com"):
            at_m = re.match(r'^@([^@]{1,80})@', url.strip())
            if at_m:
                return at_m.group(1), "mastodon"

        for pat_host, pat_path, platform in _PLATFORM_PATTERNS:
            if host == pat_host or host.endswith("." + pat_host):
                m = re.match(pat_path, path)
                if m:
                    handle = m.group(1) if m.lastindex else ""
                    # Strip query params from handle
                    handle = handle.split("?")[0].split("#")[0].strip("/")
                    return handle, platform
    except Exception:
        pass
    return "", ""


async def url_seed_handler(client: Client, seed: str) -> ModuleResult:
    """Parse URL seed → extract handle + platform, fetch real profile data."""
    url = seed.strip()
    if not url.startswith("http"):
        return ModuleResult(skipped="url_seed_handler: not a URL")

    handle, platform = _parse_platform_url(url)
    if not handle:
        return ModuleResult(error="url_seed_handler: unrecognized URL pattern: " + url[:80])

    findings: list[Finding] = []

    # Emit the handle as a lead for all platform-specific arms
    findings.append(Finding(
        kind="signal", source="url_seed_handler",
        title="URL seed: " + platform + "/@" + handle,
        url=url,
        snippet="Extracted " + platform + " handle=" + handle + " from URL=" + url[:80],
        evidence="email_keyed", tier=1,
        data={"class": "account", "platform": platform, "value": handle},
        emit_lead={"kind": "handle", "value": handle},
    ))

    # Quick profile fetch to extract identity directly
    try:
        resp = await client.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=6.0,
            follow_redirects=True,
        )
        if resp.status_code == 200:
            html = resp.text

            # Extract OG data (universal)
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)

            profile_name = ""
            if og_title_m:
                raw = og_title_m.group(1).strip()
                # Strip common suffixes
                for suffix in [" • Instagram", " (@", " | Twitter", " on Twitter",
                               " | LinkedIn", " - Pinterest", "- YouTube",
                               " | TikTok", " on TikTok", " (@" + handle + ")"]:
                    raw = raw.replace(suffix, "").strip()
                # Remove "(@handle)" from title
                raw = re.sub(r'\s*\(@[^)]{1,80}\)\s*', '', raw).strip()
                profile_name = raw

            bio = og_desc_m.group(1).strip() if og_desc_m else ""

            if profile_name and len(profile_name) > 1 and profile_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="url_seed_handler",
                    title=platform.capitalize() + " name: " + profile_name,
                    url=url,
                    snippet="OG title from " + platform + " URL=" + profile_name,
                    evidence="email_keyed", tier=1,
                    data={"class": "name", "value": profile_name},
                ))

            if bio and len(bio) > 10:
                # Extract emails from bio
                emails = re.findall(
                    r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', bio)
                for em in emails[:2]:
                    findings.append(Finding(
                        kind="identity", source="url_seed_handler",
                        title=platform.capitalize() + " bio email: " + em.lower(),
                        url=url,
                        snippet="Email from " + platform + " bio: " + em,
                        evidence="email_keyed", tier=1,
                        data={"class": "email", "value": em.lower()},
                        emit_lead={"kind": "email", "value": em.lower()},
                    ))

                # Extract URLs from bio
                urls_in_bio = re.findall(r'https?://[^\s"\'<>]{5,100}', bio)
                for bio_url in urls_in_bio[:2]:
                    findings.append(Finding(
                        kind="signal", source="url_seed_handler",
                        title=platform.capitalize() + " bio link: " + bio_url[:60],
                        url=bio_url,
                        snippet="URL from " + platform + " bio: " + bio_url,
                        evidence="email_keyed", tier=2,
                        data={"class": "webmention", "value": bio_url},
                    ))
    except Exception:
        pass

    return ModuleResult(findings=findings)
