"""Socialscan arm — email registration check on 8 major platforms.

Socialscan checks if an EMAIL is registered on:
  GitHub, GitLab, Instagram, Pinterest, Reddit, Twitter, Tumblr, Firefox Accounts

This is different from holehe — socialscan uses registration form responses
(HTTP 200 = "email already registered") not forgot-password flows.
No login, no credential probe.

Combined email coverage: holehe (121) + socialscan (8 major) = more robust email
registration detection on the most important platforms.
"""

from __future__ import annotations

import asyncio

from ..models import Finding, ModuleResult

_PROFILE_URLS = {
    "GITHUB": "https://github.com/",
    "GITLAB": "https://gitlab.com/",
    "INSTAGRAM": "https://www.instagram.com/",
    "PINTEREST": "https://www.pinterest.com/",
    "REDDIT": "https://www.reddit.com/u/",
    "TWITTER": "https://twitter.com/",
    "TUMBLR": "https://tumblr.com/",
}


async def socialscan_email(client, seed: str) -> ModuleResult:
    """Check 8 major platforms for email registration via socialscan."""
    if "@" not in seed:
        return ModuleResult(skipped="socialscan: needs an email")

    try:
        from socialscan.util import sync_execute_queries
        from socialscan.platforms import Platforms
    except ImportError:
        return ModuleResult(skipped="socialscan: not installed (pip install socialscan)")

    # Run in thread pool since sync_execute_queries is synchronous
    loop = asyncio.get_event_loop()
    try:
        results = await loop.run_in_executor(
            None,
            lambda: sync_execute_queries([seed], list(Platforms))
        )
    except Exception as exc:
        return ModuleResult(error="socialscan: " + str(exc)[:80])

    findings = []
    for r in results:
        if not r.available and not r.valid:
            # available=False, valid=True → account exists with that email
            platform_name = r.platform.__class__.__name__.upper()
            if platform_name in ("FIREFOX",):
                continue  # skip Firefox Accounts (not a social platform)
            profile_base = _PROFILE_URLS.get(platform_name, "")
            findings.append(Finding(
                kind="account", source="socialscan",
                title=platform_name.capitalize() + ": registered (email-keyed)",
                url=profile_base,
                snippet="socialscan: email registered on " + platform_name.lower(),
                evidence="email_keyed", tier=2,
                data={"platform": platform_name.lower(), "class": "account"}
            ))

    return ModuleResult(findings=findings)
