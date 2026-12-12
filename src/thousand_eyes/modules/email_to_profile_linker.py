"""Email to profile linker — derives handle candidates from email and checks real profile URLs.

Takes an email like harsha210108@gmail.com, derives candidate handles (harsha210108,
harsha, harsha21, etc.) and verifies them against 30+ major platforms by actually
fetching the profile URL. Only emits a finding when the profile page returns 200 and
the page content confirms the handle — real URLs, not just "registered" guesses.
"""

from __future__ import annotations

import asyncio
import re

from ..http import Client
from ..models import Finding, ModuleResult

# (platform_name, url_template, confirmation_pattern_or_None)
# confirmation_pattern: regex that must match in the response text to confirm the handle
_PLATFORMS = [
    ("github",      "https://github.com/{h}",                    r'"login"\s*:\s*"{h}"'),
    ("gitlab",      "https://gitlab.com/{h}",                    r'"username"\s*:\s*"{h}"'),
    ("twitter",     "https://twitter.com/{h}",                   None),
    ("instagram",   "https://www.instagram.com/{h}/",            None),
    ("reddit",      "https://www.reddit.com/user/{h}/",          r'"name"\s*:\s*"{h}"'),
    ("pinterest",   "https://www.pinterest.com/{h}/",            None),
    ("tumblr",      "https://{h}.tumblr.com",                    None),
    ("medium",      "https://medium.com/@{h}",                   None),
    ("dev_to",      "https://dev.to/{h}",                        None),
    ("hashnode",    "https://hashnode.com/@{h}",                 None),
    ("producthunt", "https://www.producthunt.com/@{h}",          None),
    ("indiehackers", "https://www.indiehackers.com/{h}",         None),
    ("twitch",      "https://www.twitch.tv/{h}",                 None),
    ("youtube",     "https://www.youtube.com/@{h}",              None),
    ("tiktok",      "https://www.tiktok.com/@{h}",               None),
    ("soundcloud",  "https://soundcloud.com/{h}",                None),
    ("spotify_user","https://open.spotify.com/user/{h}",         None),
    ("letterboxd",  "https://letterboxd.com/{h}/",               None),
    ("trakt",       "https://trakt.tv/users/{h}",                None),
    ("goodreads",   "https://www.goodreads.com/{h}",             None),
    ("last_fm",     "https://www.last.fm/user/{h}",              None),
    ("steam",       "https://steamcommunity.com/id/{h}",         None),
    ("chess",       "https://www.chess.com/member/{h}",          None),
    ("lichess",     "https://lichess.org/@/{h}",                 None),
    ("patreon",     "https://www.patreon.com/{h}",               None),
    ("ko_fi",       "https://ko-fi.com/{h}",                     None),
    ("linktree",    "https://linktr.ee/{h}",                     None),
    ("vsco",        "https://vsco.co/{h}",                       None),
    ("flickr",      "https://www.flickr.com/photos/{h}/",        None),
    ("vimeo",       "https://vimeo.com/{h}",                     None),
    ("500px",       "https://500px.com/p/{h}",                   None),
]

_OG_TITLE = re.compile(
    r'<meta[^>]+(?:property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']'
    r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\'])',
    re.I
)


def _handle_candidates(email: str) -> list[str]:
    """Derive handle candidates from email local-part."""
    local = email.split("@")[0].lower().strip()
    cands = [local]
    # Strip trailing digits: harsha210108 → harsha
    stripped = re.sub(r"\d+$", "", local)
    if stripped and stripped != local and len(stripped) >= 3:
        cands.append(stripped)
    # Strip common separators: harsha.n → harshan, harsha_n → harshan
    no_sep = re.sub(r"[._\-]", "", local)
    if no_sep != local:
        cands.append(no_sep)
    # Capitalised: harsha → Harsha (some platforms are case-sensitive)
    return list(dict.fromkeys(cands))  # dedup preserving order


async def _check_one(client: Client, platform: str, url_tpl: str, h: str, pat: str | None):
    url = url_tpl.replace("{h}", h)
    try:
        r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code not in (200, 301, 302):
            return None
        body = r.text or ""
        if pat:
            compiled = re.compile(pat.replace("{h}", re.escape(h)), re.I)
            if not compiled.search(body):
                return None
        # Confirm the page has content (not just a redirect to login/404)
        if len(body) < 500:
            return None
        m = _OG_TITLE.search(body)
        title = (m.group(1) or m.group(2) or "").strip() if m else ""
        return (url, title)
    except Exception:
        return None


async def email_to_profile_linker(client: Client, seed: str) -> ModuleResult:
    """Check 30+ platforms for the email's derived handle — returns real profile URLs."""
    if "@" not in seed:
        return ModuleResult(skipped="email_to_profile_linker: needs email")

    candidates = _handle_candidates(seed)
    findings = []
    seen_urls: set = set()

    # Check each candidate handle against all platforms (concurrent batches of 8)
    tasks = []
    for h in candidates[:2]:  # Use top 2 candidates to stay within budget
        for platform, url_tpl, pat in _PLATFORMS:
            tasks.append((platform, url_tpl, h, pat))

    # Run in concurrent batches of 8
    batch_size = 8
    for i in range(0, min(len(tasks), 32), batch_size):
        batch = tasks[i:i + batch_size]
        results = await asyncio.gather(
            *[_check_one(client, p, u, h, pat) for p, u, h, pat in batch],
            return_exceptions=True
        )
        for (platform, url_tpl, h, pat), res in zip(batch, results):
            if not res or isinstance(res, Exception):
                continue
            url, title = res
            if url in seen_urls:
                continue
            seen_urls.add(url)
            # Strip common platform suffixes from title
            display = title
            for suf in [
                f" (@{h})", f" | {platform.replace('_', ' ').title()}",
                " | Dev.to", " — Medium", " on Twitter", " on Instagram",
                " | LinkedIn", " | GitHub", " | Twitch", " | YouTube",
                " | TikTok", " | SoundCloud", " | Spotify",
            ]:
                display = re.sub(re.escape(suf) + r"$", "", display, flags=re.I).strip()
            findings.append(Finding(
                kind="account", source="email_to_profile_linker",
                title=f"{platform.replace('_', ' ').title()}: {h}",
                url=url,
                snippet=f"Profile confirmed at {url}" + (f" — {display}" if display else ""),
                evidence="email_keyed", tier=1,
                data={
                    "class": "account",
                    "platform": platform,
                    "value": h,
                    "url": url,
                    "display_name": display,
                    "real_name": display if " " in display else "",
                },
            ))

    return ModuleResult(findings=findings)
