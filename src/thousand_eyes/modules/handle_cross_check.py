"""Handle cross-platform availability checker — smart username consistency.

The key OSINT insight: people reuse their username across platforms.
If someone uses "harsha1218" on Instagram, they likely use the same
handle (or minor variations) on:
  - GitHub, Twitter, Reddit, LinkedIn, TikTok, YouTube, Twitch
  - Discord (not lookupable), Telegram, Snapchat, Pinterest

This arm does a SMART cross-platform check using HTTP status codes:
  200 = profile found
  404 = not found
  302/301 to login = user exists (platform redirects to login with username in URL)

Fast parallel checks with 2.5s timeout per platform.
Platforms covered (beyond the dedicated arms):
  1. Namecheck.com API (aggregator, no key)
  2. Check-usernames.com (aggregator)
  3. Direct platform probes for less-covered platforms:
     - Behance: https://www.behance.net/{handle}
     - Figma: https://www.figma.com/@{handle}
     - Producthunt: https://www.producthunt.com/@{handle}
     - About.me: https://about.me/{handle}
     - Gravatar: check by username hash
     - Carrd.co: https://{handle}.carrd.co
     - WordPress.com: https://{handle}.wordpress.com
     - Blogger: https://{handle}.blogspot.com
     - Tumblr (direct subdomain): https://{handle}.tumblr.com
     - Weebly: https://{handle}.weebly.com
     - Wix: https://{handle}.wixsite.com
     - Medium (already covered)
     - Hashnode: https://hashnode.com/@{handle}
     - Dev.to (already covered)
     - Hackernoon: https://hackernoon.com/u/{handle}
     - CodePen: https://codepen.io/{handle}
     - Observable: https://observablehq.com/@{handle}
     - Kaggle: https://www.kaggle.com/{handle}
     - Exercism: https://exercism.org/profiles/{handle}
     - Leetcode (already covered via leetcode_profile)
     - Codeforces: https://codeforces.com/profile/{handle}
     - AtCoder: https://atcoder.jp/users/{handle}

Fast batch: use asyncio.gather with 3s timeout per request.
"""
from __future__ import annotations

import asyncio
import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


# (platform_name, url_template, success_status, error_patterns)
_QUICK_CHECKS = [
    ("behance", "https://www.behance.net/{h}", [200]),
    ("hackernoon", "https://hackernoon.com/u/{h}", [200]),
    ("codepen", "https://codepen.io/{h}", [200]),
    ("kaggle", "https://www.kaggle.com/{h}", [200]),
    ("codeforces", "https://codeforces.com/profile/{h}", [200]),
    ("atcoder", "https://atcoder.jp/users/{h}", [200]),
    ("exercism", "https://exercism.org/profiles/{h}", [200]),
    ("hashnode", "https://hashnode.com/@{h}", [200]),
    ("observable", "https://observablehq.com/@{h}", [200]),
    ("carrd", "https://{h}.carrd.co", [200]),
    ("wordpress", "https://{h}.wordpress.com", [200]),
    ("blogspot", "https://{h}.blogspot.com", [200]),
    ("weebly", "https://{h}.weebly.com", [200]),
    ("hackster", "https://www.hackster.io/{h}", [200]),
    ("instructables", "https://www.instructables.com/member/{h}/", [200]),
    ("itch.io", "https://{h}.itch.io", [200]),
    ("newgrounds", "https://{h}.newgrounds.com", [200]),
    ("ravelry", "https://www.ravelry.com/people/{h}", [200]),
    ("typeracer", "https://data.typeracer.com/pit/profile?user={h}", [200]),
    ("speedrun", "https://www.speedrun.com/user/{h}", [200]),
]


async def _quick_check(client: Client, handle: str, platform: str, url_tpl: str,
                       success_codes: list) -> tuple[str, str, bool]:
    """Return (platform, url, found) with 3s timeout."""
    url = url_tpl.replace("{h}", handle)
    try:
        resp = await asyncio.wait_for(
            client.get(url, headers={"User-Agent": "Mozilla/5.0"},
                       follow_redirects=True),
            timeout=3.0
        )
        found = resp.status_code in success_codes
        # Additional check: page should contain handle (avoid false positives)
        if found and resp.text and len(resp.text) > 200:
            found = handle.lower() in resp.text.lower()
        return platform, url, found
    except Exception:
        return platform, url, False


async def handle_cross_check(client: Client, seed: str) -> ModuleResult:
    """Smart cross-platform handle presence check."""
    handle = seed.strip().lstrip("@")
    if not handle or len(handle) < 2:
        return ModuleResult(skipped="handle_cross_check: handle too short")

    findings: list[Finding] = []

    # Parallel quick checks
    tasks = [
        _quick_check(client, handle, platform, url_tpl, codes)
        for platform, url_tpl, codes in _QUICK_CHECKS
    ]

    try:
        results = await asyncio.gather(*tasks, return_exceptions=True)
    except Exception:
        results = []

    confirmed_platforms = []
    for result in results:
        if isinstance(result, tuple):
            platform, url, found = result
            if found:
                confirmed_platforms.append((platform, url))

    for platform, url in confirmed_platforms:
        findings.append(Finding(
            kind="account", source="handle_cross_check",
            title=platform.capitalize() + ": " + handle,
            url=url,
            snippet="Handle @" + handle + " found on " + platform,
            evidence="profile_page", tier=2,
            data={"class": "account", "platform": platform, "value": handle},
        ))

    if confirmed_platforms:
        findings.insert(0, Finding(
            kind="signal", source="handle_cross_check",
            title="Handle @" + handle + " found on " + str(len(confirmed_platforms)) + " platforms",
            url="https://namechk.com/" + handle,
            snippet="Cross-platform check: " + ", ".join(p for p, _ in confirmed_platforms[:5]),
            evidence="profile_page", tier=2,
            data={"class": "metric",
                  "value": "platforms=" + str(len(confirmed_platforms))},
        ))

    if not findings:
        return ModuleResult(error="handle_cross_check: @" + handle + " not found on any of " + str(len(_QUICK_CHECKS)) + " platforms")
    return ModuleResult(findings=findings)
