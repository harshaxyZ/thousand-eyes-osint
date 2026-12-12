"""Holehe arm — email-to-account sweep across 121 platforms.

Holehe checks if an email address is registered on each platform by using
registration/forgot-password flows — no login, no credential probe.
Every hit is email-keyed evidence (the email was the query key).
"""

from __future__ import annotations

import asyncio
import importlib
import pkgutil
from typing import Any

from ..http import Client, describe
from ..models import Finding, ModuleResult

_HOLEHE_MODULES: list | None = None


def _load_holehe_modules() -> list:
    """Lazy-load all holehe module functions."""
    global _HOLEHE_MODULES
    if _HOLEHE_MODULES is not None:
        return _HOLEHE_MODULES

    out = []
    try:
        import holehe.modules
        for cat in pkgutil.iter_modules(holehe.modules.__path__):
            cat_mod = importlib.import_module("holehe.modules." + cat.name)
            for site in pkgutil.iter_modules(cat_mod.__path__):
                try:
                    m = importlib.import_module(
                        "holehe.modules." + cat.name + "." + site.name
                    )
                    fn = getattr(m, site.name, None)
                    if fn and asyncio.iscoroutinefunction(fn):
                        out.append((site.name, fn))
                except Exception:
                    pass
    except ImportError:
        pass
    _HOLEHE_MODULES = out
    return out


async def holehe(client: Client, seed: str) -> ModuleResult:
    """Check 121 platforms for email registration via holehe."""
    if "@" not in seed:
        return ModuleResult(skipped="holehe: needs an email")

    mods = _load_holehe_modules()
    if not mods:
        return ModuleResult(skipped="holehe: not installed (pip install holehe)")

    # Holehe needs its own httpx.AsyncClient (uses trio internally for some)
    try:
        import httpx as _httpx
        holehe_client = _httpx.AsyncClient()
    except Exception as exc:
        return ModuleResult(error="holehe: can't create client: " + str(exc))

    # Gather all checks in one burst with individual timeouts
    results: list[dict] = []
    batch_size = 20

    async def run_one(name: str, fn) -> None:
        out: list = []
        try:
            await asyncio.wait_for(fn(seed, holehe_client, out), timeout=8.0)
        except Exception:
            pass
        results.extend(out)

    try:
        for i in range(0, len(mods), batch_size):
            batch = mods[i:i + batch_size]
            await asyncio.gather(*[run_one(name, fn) for name, fn in batch],
                                 return_exceptions=True)
    finally:
        try:
            await holehe_client.aclose()
        except Exception:
            pass

    # Map holehe platform names (lowercase) to real profile URL templates.
    # {handle} is replaced with the email local-part.
    _PROFILE_URL: dict[str, str] = {
        "twitter": "https://twitter.com/{handle}",
        "x": "https://x.com/{handle}",
        "instagram": "https://www.instagram.com/{handle}/",
        "facebook": "https://www.facebook.com/{handle}",
        "github": "https://github.com/{handle}",
        "gitlab": "https://gitlab.com/{handle}",
        "reddit": "https://www.reddit.com/u/{handle}",
        "tumblr": "https://{handle}.tumblr.com",
        "pinterest": "https://www.pinterest.com/{handle}/",
        "snapchat": "https://www.snapchat.com/add/{handle}",
        "tiktok": "https://www.tiktok.com/@{handle}",
        "spotify": "https://open.spotify.com/user/{handle}",
        "soundcloud": "https://soundcloud.com/{handle}",
        "lastfm": "https://www.last.fm/user/{handle}",
        "myspace": "https://myspace.com/{handle}",
        "flickr": "https://www.flickr.com/people/{handle}/",
        "vimeo": "https://vimeo.com/{handle}",
        "imgur": "https://imgur.com/user/{handle}",
        "medium": "https://medium.com/@{handle}",
        "quora": "https://www.quora.com/profile/{handle}",
        "wordpress": "https://{handle}.wordpress.com",
        "steam": "https://steamcommunity.com/id/{handle}",
        "twitch": "https://www.twitch.tv/{handle}",
        "discord": "https://discord.com/users/{handle}",
        "linkedin": "https://www.linkedin.com/in/{handle}",
        "deviantart": "https://www.deviantart.com/{handle}",
        "behance": "https://www.behance.net/{handle}",
        "dribbble": "https://dribbble.com/{handle}",
        "500px": "https://500px.com/p/{handle}",
        "patreon": "https://www.patreon.com/{handle}",
        "etsy": "https://www.etsy.com/shop/{handle}",
        "ebay": "https://www.ebay.com/usr/{handle}",
        "amazon": "https://www.amazon.com/gp/profile/amzn1.account.{handle}",
        "imdb": "https://www.imdb.com/user/{handle}/",
        "letterboxd": "https://letterboxd.com/{handle}/",
        "goodreads": "https://www.goodreads.com/{handle}",
        "chess": "https://www.chess.com/member/{handle}",
        "lichess": "https://lichess.org/@/{handle}",
        "kahoot": "https://create.kahoot.it/profiles/{handle}",
        "apple": "https://discussions.apple.com/profile/{handle}",
        "adobe": "https://account.adobe.com/",
        "netflix": "https://www.netflix.com/",
        "badoo": "https://badoo.com/profile/{handle}",
        "ok": "https://ok.ru/{handle}",
        "vk": "https://vk.com/{handle}",
        "protonmail": "https://mail.proton.me/",
        "mailru": "https://mail.ru/",
        "yahoo": "https://yahoo.com/",
        "google": "https://myaccount.google.com/",
        "hubspot": "https://app.hubspot.com/",
        "deezer": "https://www.deezer.com/en/profile/{handle}",
        "myanimelist": "https://myanimelist.net/profile/{handle}",
        "smashcast": "https://smashcast.tv/{handle}",
        "bitly": "https://bitly.com/{handle}",
        "eventbrite": "https://www.eventbrite.com/u/{handle}/",
        "samsung": "https://account.samsung.com/",
        "shutterstock": "https://www.shutterstock.com/g/{handle}",
        "envato": "https://envato.com/u/{handle}",
        "freelancer": "https://www.freelancer.com/u/{handle}",
        "fiverr": "https://www.fiverr.com/{handle}",
        "pe": "https://www.pastebin.com/u/{handle}",
        "pastebin": "https://pastebin.com/u/{handle}",
    }

    local_part = seed.split("@")[0] if "@" in seed else ""

    findings = []
    for r in results:
        if not isinstance(r, dict):
            continue
        if not r.get("exists"):
            continue
        if r.get("rateLimit"):
            continue
        name = str(r.get("name") or r.get("domain") or "unknown")
        domain = str(r.get("domain") or "")
        # holehe returns a profile URL for some platforms; prefer it over our template
        url = str(r.get("profileUrl") or r.get("profile_url") or "")
        if not url and local_part:
            # Build the real profile URL from email local-part + platform template
            key = name.lower().split(".")[0]  # "twitter" from "Twitter" or "twitter.com"
            tmpl = _PROFILE_URL.get(key)
            if tmpl:
                url = tmpl.replace("{handle}", local_part)
        if not url:
            url = "https://" + domain if domain else ""
        # Email recovery address: strong additional evidence
        recovery = r.get("emailrecovery")
        phone = r.get("phoneNumber")
        snippet = "holehe: " + name + " account found"
        if recovery:
            snippet += " | recovery=" + str(recovery)[:60]
        if phone:
            snippet += " | phone=" + str(phone)[:20]

        findings.append(Finding(
            kind="account", source="holehe",
            title=name + ": registered (email-keyed)",
            url=url, snippet=snippet,
            evidence="email_keyed", tier=2,
            data={"platform": name, "class": "account",
                  "recovery_email": str(recovery or ""),
                  "phone": str(phone or "")}
        ))

        # Phone number extracted from account as a lead
        if phone and str(phone).strip():
            findings.append(Finding(
                kind="signal", source="holehe",
                title="phone on " + name,
                url=url, snippet="holehe phone=" + str(phone)[:40],
                tier=2, data={"class": "phone", "value": str(phone).strip()}
            ))

    return ModuleResult(findings=findings)
