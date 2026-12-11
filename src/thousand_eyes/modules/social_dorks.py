"""Social and professional profiles found by searching for the handle.

The sweep can only find a site that answers a plain request. LinkedIn, Instagram, X,
Facebook and Snapchat either block anonymous lookup or need a session, so the only way to
see whether a profile exists there is a search engine that has already indexed it.

What this returns is a CANDIDATE, and the difference matters: measured on a real handle,
`site:linkedin.com "handle"` returned LinkedIn's own login page, its company page and two
unrelated people, and `site:instagram.com "handle"` returned three different strangers whose
usernames merely contain the handle. So a result becomes a finding only when its URL is that
platform's profile shape for this exact handle. Whether the profile is the subject's is
decided later, by the page itself (workers/verify.py), never by the handle matching.
"""

from __future__ import annotations

import time

from ..http import Client, describe
from ..models import Finding, ModuleResult
from .search_arm import serp_rows

# platform -> (query host, a predicate on the path)
PLATFORMS = (
    ("linkedin",    "linkedin.com",      lambda p: p.lower().startswith("/in/")),
    ("instagram",   "instagram.com",     lambda p: len([x for x in p.split("/") if x]) == 1),
    ("x",           "x.com",             lambda p: len([x for x in p.split("/") if x]) == 1),
    ("facebook",    "facebook.com",      lambda p: len([x for x in p.split("/") if x]) == 1),
    ("snapchat",    "snapchat.com",      lambda p: p.lower().startswith("/@")),
    ("pinterest",   "pinterest.com",     lambda p: len([x for x in p.split("/") if x]) == 1),
    ("tiktok",      "tiktok.com",        lambda p: p.lower().startswith("/@")),
    ("reddit",      "reddit.com",        lambda p: "/u/" in p.lower() or "/user/" in p.lower()),
    ("github",      "github.com",        lambda p: len([x for x in p.split("/") if x]) == 1),
    ("gitlab",      "gitlab.com",        lambda p: len([x for x in p.split("/") if x]) == 1),
    ("medium",      "medium.com",        lambda p: p.lower().startswith("/@")),
    ("twitch",      "twitch.tv",         lambda p: len([x for x in p.split("/") if x]) == 1),
    ("youtube",     "youtube.com",       lambda p: "/channel/" in p or "/@" in p),
    ("steam",       "steamcommunity.com",lambda p: "/id/" in p.lower()),
    ("flickr",      "flickr.com",        lambda p: "/people/" in p.lower()),
    ("tumblr",      "tumblr.com",        lambda p: len([x for x in p.split("/") if x]) == 1),
)

# paths that exist on every platform and belong to nobody
NOT_A_PROFILE = {"/", "/login", "/company", "/about", "/explore", "/accounts", "/signup",
                 "/search", "/home", "/i/flow/login", "/p/", "/reel/"}


def _path(url: str) -> str:
    try:
        from urllib.parse import urlparse
        return urlparse(url).path or "/"
    except Exception:
        return "/"


def profile_url(platform_host: str, url: str, handle: str) -> bool:
    """Is this URL that platform's profile shape for exactly this handle?"""
    low = str(url or "").lower()
    h = str(handle or "").strip().lstrip("@").lower()
    if not h or platform_host.lower() not in low:
        return False
    p = _path(url).lower()
    if not p or p in NOT_A_PROFILE:
        return False
    # the handle has to be the whole segment, not a substring: @subjectxyz_091004 is a
    # different person, and a substring test would have made three strangers into accounts
    segs = [s.lstrip("@") for s in p.split("/") if s]
    if not any(s == h for s in segs):
        return False
    return True


async def social_dorks(client: Client, seed: str) -> ModuleResult:
    handle = (seed.split("@")[0] if "@" in seed else seed).strip().lstrip("@")
    if len(handle) < 3:
        return ModuleResult(skipped="social_dorks: seed is too short to search")
    out, errors, seen = [], [], set()
    # Bounded like every other arm: five searches at a search engine's pace is a wait, and
    # a module that outlives its grant is worse than one that reports what it got.
    stop = time.monotonic() + 45.0  # 16 platforms, ~2.8s each at search engine pace
    for platform, host, shape in PLATFORMS:
        if time.monotonic() >= stop:
            errors.append("budget spent before " + platform)
            break
        q = 'site:%s "%s"' % (host, handle)
        try:
            rows, available = await serp_rows(client, q, timeout=7.0)
        except Exception as exc:
            errors.append(platform + ": " + describe(exc))
            continue
        if not available:
            errors.append(platform + ": search backend unavailable for this query")
            continue
        for row in rows:
            url = row[0] if isinstance(row, (tuple, list)) and row else ""
            title = row[1] if isinstance(row, (tuple, list)) and len(row) > 1 else ""
            if not profile_url(host, url, handle):
                continue
            if url in seen:
                continue
            seen.add(url)
            out.append(Finding(
                kind="account", source=platform, title=str(title)[:120], url=url,
                snippet="found by search: site:%s %r" % (host, handle),
                evidence="handle_only", tier=2,
                data={"platform": platform, "class": "account", "from": "social_dorks"}))
    if not out and errors:
        return ModuleResult(error="social_dorks: " + "; ".join(errors)[:160])
    return ModuleResult(findings=out, error="; ".join(errors)[:160] if errors else None)
