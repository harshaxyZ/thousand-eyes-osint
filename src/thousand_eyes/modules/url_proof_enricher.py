"""URL proof enricher — confirms real profile URLs for handles derived from email.

Takes an email seed, derives the handle from the local-part, and actively checks
each known social platform with a lightweight GET to confirm the profile exists.
Only emits a Finding when the platform responds with HTTP 200.
"""

from __future__ import annotations

import asyncio

from ..http import Client
from ..models import Finding, ModuleResult

# (platform_label, url_template, url_key)
# url_template uses {handle}; url_key is for the Finding data dict
_PLATFORMS: list[tuple[str, str]] = [
    ("Instagram",   "https://www.instagram.com/{handle}/"),
    ("Twitter",     "https://twitter.com/{handle}"),
    ("Facebook",    "https://www.facebook.com/{handle}"),
    ("Snapchat",    "https://www.snapchat.com/add/{handle}"),
    ("TikTok",      "https://www.tiktok.com/@{handle}"),
    ("Pinterest",   "https://www.pinterest.com/{handle}/"),
    ("Reddit",      "https://www.reddit.com/u/{handle}"),
    ("GitHub",      "https://github.com/{handle}"),
    ("GitLab",      "https://gitlab.com/{handle}"),
    ("YouTube",     "https://www.youtube.com/@{handle}"),
    ("Twitch",      "https://www.twitch.tv/{handle}"),
    ("SoundCloud",  "https://soundcloud.com/{handle}"),
    ("Medium",      "https://medium.com/@{handle}"),
    ("Tumblr",      "https://{handle}.tumblr.com"),
    ("Dribbble",    "https://dribbble.com/{handle}"),
    ("Behance",     "https://www.behance.net/{handle}"),
    ("DeviantArt",  "https://www.deviantart.com/{handle}"),
    ("Patreon",     "https://www.patreon.com/{handle}"),
    ("Vimeo",       "https://vimeo.com/{handle}"),
    ("Flickr",      "https://www.flickr.com/people/{handle}/"),
    ("Last.fm",     "https://www.last.fm/user/{handle}"),
    ("Letterboxd",  "https://letterboxd.com/{handle}/"),
    ("Keybase",     "https://keybase.io/{handle}"),
    ("Steam",       "https://steamcommunity.com/id/{handle}"),
    ("Chess.com",   "https://www.chess.com/member/{handle}"),
    ("Lichess",     "https://lichess.org/@/{handle}"),
    ("HackerNews",  "https://news.ycombinator.com/user?id={handle}"),
    ("Bitbucket",   "https://bitbucket.org/{handle}"),
    ("npm",         "https://www.npmjs.com/~{handle}"),
]

# Platforms that commonly block / redirect non-auth requests — we still emit
# the URL as a candidate but do not mark url_resolved=True.
_LIKELY_BLOCKED = {"Facebook", "LinkedIn"}


async def url_proof_enricher(client: Client, seed: str) -> ModuleResult:
    """Confirm real profile URLs for handles derived from the seed email's local-part."""
    if "@" not in seed:
        return ModuleResult(skipped="url_proof_enricher: email seed only")

    handle = seed.split("@")[0]
    if not handle or len(handle) < 2:
        return ModuleResult(skipped="url_proof_enricher: local-part too short")

    findings: list[Finding] = []

    async def check(platform: str, url_tmpl: str) -> None:
        url = url_tmpl.replace("{handle}", handle)
        try:
            resp = await asyncio.wait_for(
                client.get(url, cache=True, timeout=8.0), timeout=10.0
            )
            status = getattr(resp, "status_code", None)
            if status == 200:
                findings.append(Finding(
                    kind="account",
                    source="url_proof_enricher",
                    title=f"{platform}: {handle}",
                    url=url,
                    snippet=f"{platform} profile at {url} returned HTTP 200",
                    evidence="email_keyed",
                    tier=1,
                    data={
                        "platform": platform,
                        "handle": handle,
                        "url_resolved": True,
                        "http_status": status,
                    }
                ))
        except Exception:
            # Timeouts and connection errors are silent; platform simply skipped.
            pass

    # Run all checks concurrently, up to 8 at a time, to stay polite.
    sem = asyncio.Semaphore(8)

    async def bounded_check(platform: str, url_tmpl: str) -> None:
        async with sem:
            await check(platform, url_tmpl)

    await asyncio.gather(
        *[bounded_check(p, t) for p, t in _PLATFORMS],
        return_exceptions=True,
    )

    if not findings:
        return ModuleResult(findings=[], checked=len(_PLATFORMS))
    return ModuleResult(findings=findings, checked=len(_PLATFORMS))
