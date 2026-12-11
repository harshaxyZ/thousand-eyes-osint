"""Social-Analyzer arm — 999-site username presence sweep.

Uses the qeeqbox/social-analyzer dataset which covers games, hobbies,
coding, music, finance, adult (skipped by default), and more.
Checks all sites where the account might exist by pattern matching.

Combined with WMN (691) + Sherlock (482), this takes total coverage to
~2200 unique site checks per handle sweep.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import NamedTuple

from ..http import Client, describe
from ..models import Finding, ModuleResult

_SITES: list | None = None


def _find_sites_json() -> Path | None:
    """Locate social-analyzer's sites.json via importlib (works for any install)."""
    # 1. Try importlib.resources (Python 3.9+ standard, works in any venv)
    try:
        import importlib.resources as ir
        pkg = ir.files("social_analyzer")
        p = pkg.joinpath("data/sites.json")
        # Materialise to a real path
        with ir.as_file(p) as real:
            if real.exists():
                return real
    except Exception:
        pass

    # 2. Try the hyphenated package name (installed as 'social-analyzer')
    for pkg_name in ("social-analyzer", "social_analyzer"):
        try:
            import importlib.util
            spec = importlib.util.find_spec(pkg_name.replace("-", "_"))
            if spec and spec.origin:
                base = Path(spec.origin).parent
                candidate = base / "data" / "sites.json"
                if candidate.exists():
                    return candidate
        except Exception:
            pass

    # 3. Walk site-packages for any folder containing data/sites.json
    import site
    for sp in site.getsitepackages() if hasattr(site, "getsitepackages") else []:
        for name in ("social-analyzer", "social_analyzer"):
            candidate = Path(sp) / name / "data" / "sites.json"
            if candidate.exists():
                return candidate
    # Also user site
    user_sp = site.getusersitepackages() if hasattr(site, "getusersitepackages") else ""
    if user_sp:
        for name in ("social-analyzer", "social_analyzer"):
            candidate = Path(user_sp) / name / "data" / "sites.json"
            if candidate.exists():
                return candidate

    return None


def _load_sites() -> list:
    global _SITES
    if _SITES is not None:
        return _SITES

    path = _find_sites_json()
    if not path:
        _SITES = []
        return _SITES

    try:
        data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        raw = data.get("websites_entries", [])
        sites = []
        for s in raw:
            if str(s.get("nsfw", "false")).lower() == "true":
                continue
            url = s.get("url", "")
            if "{username}" not in url:
                continue
            detections = s.get("detections", [])
            if not detections:
                continue
            sites.append({
                "url": url,
                "detections": detections,
                "type": s.get("type", ""),
                "rank": s.get("global_rank", 0),
                "timeout": max(5, min(15, int(s.get("timeout") or 8))),
            })
        _SITES = sorted(sites, key=lambda x: -(x["rank"] or 0))
    except Exception:
        _SITES = []
    return _SITES


def _check_detection(body: str, detections: list) -> bool:
    """True if the page shows the account exists."""
    for d in detections:
        dtype = d.get("type", "")
        ret = str(d.get("return", "true")).lower()
        string = d.get("string", "")
        if dtype == "advanced":
            if ret == "false":
                # Page should NOT contain this string for account to exist
                if string and string in body:
                    return False
                continue
            else:
                if string and string in body:
                    return True
        elif dtype in ("shared", "mediawiki"):
            # Template-based detection: existence by HTTP status
            pass
    # Default: 200 status = exists (checked by caller)
    return True


async def _check_one(client: Client, url: str, timeout: float,
                     detections: list) -> bool | None:
    """Returns True (found), False (not found), None (error/skip)."""
    try:
        resp = await client.get(url, timeout=timeout)
        if resp.status_code == 404:
            return False
        if resp.status_code == 200:
            return _check_detection(resp.text, detections)
        if resp.status_code in (429, 503, 403):
            return None  # rate-limited / blocked, skip
        return False
    except Exception:
        return None


async def social_analyzer_sweep(client: Client, seed: str) -> ModuleResult:
    """Sweep 999 sites from social-analyzer for the given handle."""
    handle = seed.split("@")[0] if "@" in seed else seed
    if len(handle) < 3:
        return ModuleResult(skipped="social_analyzer: handle too short")

    sites = _load_sites()
    if not sites:
        return ModuleResult(skipped="social_analyzer: dataset not found (install social-analyzer)")

    # All 999 sites, sorted by global rank
    to_check = sites

    # Concurrency: 25 at a time
    semaphore = asyncio.Semaphore(25)
    findings = []

    async def check(site: dict) -> None:
        url = site["url"].replace("{username}", handle)
        async with semaphore:
            found = await _check_one(client, url, site["timeout"], site["detections"])
        if found is True:
            # Extract platform name from URL
            from urllib.parse import urlsplit
            host = (urlsplit(url).hostname or "").lower().lstrip("www.")
            platform = host.split(".")[0] if "." in host else host
            findings.append(Finding(
                kind="account", source="social_analyzer",
                title=platform + ": " + handle,
                url=url, snippet="social-analyzer: " + site.get("type", "unknown") + " | " + url[:60],
                evidence="body_named", tier=3,
                data={"platform": platform, "class": "account",
                      "category": site.get("type", "")}
            ))

    tasks = [check(s) for s in to_check]
    try:
        await asyncio.gather(*tasks, return_exceptions=True)
    except Exception:
        pass

    return ModuleResult(findings=findings)
