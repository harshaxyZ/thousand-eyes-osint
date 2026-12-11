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
            proc.kill()
            return (None, "timeout")
    except FileNotFoundError:
        return (None, "missing")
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

    decoy = await _decoy_sites(exe, 150.0)
    handle = seed.split("@")[0] if "@" in seed else seed
    # Lazy import to avoid circular dep
    try:
        from .platform_urls import resolve as _resolve_url
    except Exception:
        _resolve_url = None
    found = []
    for site in sites:
        if site in decoy:
            continue  # fires on an impossible address -> not evidence
        profile_url = ""
        if _resolve_url:
            profile_url = _resolve_url(site, handle)
        found.append(Finding(
            kind="account", source="user-scanner", title=site + ": " + handle,
            url=profile_url, snippet="[" + site + "] email registration confirmed",
            evidence="body_named", tier=2,
            data={"platform": site, "constellation": ["user-scanner"],
                  "handle": handle,
                  "url_resolved": bool(profile_url),
                  "note": "" if profile_url else "profile URL not resolved"}))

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
