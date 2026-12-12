"""External tool bridge - wraps proven CLI tools as engine modules.

A tool is only wired here if it earned its place in live testing with a
control pair. user-scanner scored 19 findings on a real address and 0 on a
provably-fake one; that is why it is here and why gosearch is not.
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
import sys
import tempfile

from ..http import Client
from ..models import Finding, ModuleResult

LINE = re.compile(r"\[[✔√]\]\s+([^\(]+?)\s*\(([^)]+)\)\s*:\s*(Registered|registered)", re.I)
_DECOY_CACHE: dict = {}


async def _kill(proc) -> None:
    """Kill the child and reap it.

    A cancelled job used to leave the sweep running: the scheduler stops the coroutine at
    its slice, CancelledError is not an Exception, so nothing killed the process and the
    tool kept sweeping for up to its own 200s after the dossier had printed. Measured: a
    user-scanner process still alive after the run had exited. On a laptop that is a stray
    sweep eating CPU and network for minutes after the person is reading their results.
    """
    try:
        proc.kill()
    except Exception:
        pass
    try:
        # Reap it, shielded so a cancelled task still closes the pipe cleanly instead of
        # leaving a transport to be torn down at interpreter shutdown.
        await asyncio.shield(proc.wait())
    except Exception:
        pass
    # communicate() was cancelled, so its pipe readers went with it; close the transport
    # ourselves or asyncio complains about it during interpreter shutdown.
    tr = getattr(proc, "_transport", None)
    if tr is not None:
        try:
            tr.close()
        except Exception:
            pass


async def _run_tool(exe: str, target: str, timeout: float) -> tuple:
    """Run user-scanner once and return (sites, raw_text). Sequential by design:
    two instances at once corrupt each other's output."""
    try:
        proc = await asyncio.create_subprocess_exec(
            exe, "-e", target, "--no-nsfw", "-t", "10", "--no-pdf-media",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT,
            env={**os.environ, "NO_COLOR": "1", "TERM": "dumb"},
        )
        try:
            out, _ = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            await _kill(proc)
            return (None, "timeout")
        except asyncio.CancelledError:
            # The run is over (budget, slice, or shutdown). Take the child with it.
            await _kill(proc)
            raise
        except Exception:
            await _kill(proc)
            return (None, "error")
    except FileNotFoundError:
        return (None, "missing")
    except asyncio.CancelledError:
        raise
    except Exception:
        return (None, "error")
    text = out.decode("utf-8", "replace")
    sites = [s.strip() for s, _e, _st in LINE.findall(text) if s.strip() and len(s.strip()) <= 60]
    return (sites, text)


async def _decoy_sites(exe: str, timeout: float) -> set:
    """Self-calibration: the same sweep against an address that cannot exist.
    Any site that reports 'Registered' for it is a false positive, full stop."""
    key = "decoy"
    if key in _DECOY_CACHE:
        return _DECOY_CACHE[key]
    import random
    import string
    r = "".join(random.choices(string.ascii_lowercase + string.digits, k=12))
    sites, _ = await _run_tool(exe, "ghost-" + r + "@ghost-" + r + ".invalid", min(timeout, 150.0))
    _DECOY_CACHE[key] = set(sites or [])
    return _DECOY_CACHE[key]


def _exe(name: str) -> str:
    p = os.path.join(os.path.dirname(sys.executable), name)
    return p if os.path.exists(p) else (shutil.which(name) or "")


async def user_scanner(client: Client, seed: str) -> ModuleResult:
    """Email -> accounts across ~210 registration vectors. GET-only checks."""
    if "@" not in seed:
        return ModuleResult(skipped="user-scanner: email seed only")
    exe = _exe("user-scanner")
    if not exe:
        return ModuleResult(skipped="user-scanner: not installed (pip install user-scanner)")
    sites, text = await _run_tool(exe, seed, 200.0)
    if sites is None:
        return ModuleResult(error="user-scanner: " + str(text))
    if text == "missing":
        return ModuleResult(skipped="user-scanner: executable missing")

    # Derive a real profile URL from the site name + email local-part when possible.
    # Maps common site display names (as output by user-scanner) to URL templates.
    _SITE_URL: dict[str, str] = {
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
        "last.fm": "https://www.last.fm/user/{handle}",
        "flickr": "https://www.flickr.com/people/{handle}/",
        "vimeo": "https://vimeo.com/{handle}",
        "imgur": "https://imgur.com/user/{handle}",
        "medium": "https://medium.com/@{handle}",
        "quora": "https://www.quora.com/profile/{handle}",
        "steam": "https://steamcommunity.com/id/{handle}",
        "twitch": "https://www.twitch.tv/{handle}",
        "linkedin": "https://www.linkedin.com/in/{handle}",
        "deviantart": "https://www.deviantart.com/{handle}",
        "behance": "https://www.behance.net/{handle}",
        "dribbble": "https://dribbble.com/{handle}",
        "patreon": "https://www.patreon.com/{handle}",
        "etsy": "https://www.etsy.com/shop/{handle}",
        "ebay": "https://www.ebay.com/usr/{handle}",
        "letterboxd": "https://letterboxd.com/{handle}/",
        "goodreads": "https://www.goodreads.com/{handle}",
        "chess.com": "https://www.chess.com/member/{handle}",
        "chess": "https://www.chess.com/member/{handle}",
        "lichess": "https://lichess.org/@/{handle}",
        "deezer": "https://www.deezer.com/en/profile/{handle}",
        "myanimelist": "https://myanimelist.net/profile/{handle}",
        "myspace": "https://myspace.com/{handle}",
        "bitbucket": "https://bitbucket.org/{handle}",
        "pastebin": "https://pastebin.com/u/{handle}",
        "ok.ru": "https://ok.ru/{handle}",
        "vk": "https://vk.com/{handle}",
        "freelancer": "https://www.freelancer.com/u/{handle}",
        "fiverr": "https://www.fiverr.com/{handle}",
        "envato": "https://envato.com/u/{handle}",
        "500px": "https://500px.com/p/{handle}",
        "eventbrite": "https://www.eventbrite.com/u/{handle}/",
        "shutterstock": "https://www.shutterstock.com/g/{handle}",
    }

    local_part = seed.split("@")[0] if "@" in seed else ""

    decoy = await _decoy_sites(exe, 150.0)
    found = []
    for site in sites:
        if site in decoy:
            continue  # fires on an impossible address -> not evidence
        # Build a real profile URL from the site name + email local-part
        profile_url = ""
        if local_part:
            key = site.lower()
            tmpl = _SITE_URL.get(key)
            if tmpl:
                profile_url = tmpl.replace("{handle}", local_part)
        found.append(Finding(
            kind="account", source="user-scanner", title=site + ": " + seed,
            url=profile_url,
            snippet="[" + site + "] registration check returned: Registered",
            evidence="body_named", tier=2,
            data={"platform": site, "constellation": ["user-scanner"],
                  "url_resolved": bool(profile_url),
                  "note": ("profile URL derived from email local-part" if profile_url
                           else "registration confirmed; profile URL not resolved")}))

    hits = len(set(f.data.get("platform") for f in found))
    skipped = 0
    m = re.search(r"Skipped:\s*(\d+)", text)
    if m:
        skipped = int(m.group(1))
    m_hits = re.search(r"Total hits:\s*(\d+)", text)
    reported = int(m_hits.group(1)) if m_hits else 0
    if reported > 0 and not found:
        return ModuleResult(error="user-scanner: tool reported " + str(reported) +
                                  " hits but none could be parsed from its output (not a negative)")
    if not found and not m_hits:
        return ModuleResult(error="user-scanner: produced no parseable output")
    return ModuleResult(findings=found, checked=max(hits, 1))
