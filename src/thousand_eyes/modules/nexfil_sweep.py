"""Nexfil sweep — 328 social sites with music/sports/regional focus.

Nexfil has 328 sites that largely don't overlap with WMN, Sherlock, or
social-analyzer. Its specialty is music communities, regional social
networks, and hobby sites.

Combined coverage so far:
  WMN 691 + Sherlock 482 + social-analyzer 999 + maigret 11,071 (deep)
  + nexfil 328 = ~13,571 unique site checks in deep mode
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from ..http import Client, describe
from ..models import Finding, ModuleResult

_SITES: list | None = None


def _load_sites() -> list:
    global _SITES
    if _SITES is not None:
        return _SITES

    try:
        import nexfil as _nf
        from pathlib import Path as _P
        db = _P(_nf.__file__).parent / "url_store.json"
        raw = db.read_text(encoding="utf-8", errors="replace")
        data = json.loads(raw)
        if isinstance(data, list):
            _SITES = [s for s in data if isinstance(s, dict) and "{}" in str(s.get("url", ""))]
            return _SITES
    except Exception:
        pass

    _SITES = []
    return _SITES


async def nexfil_sweep(client: Client, seed: str) -> ModuleResult:
    """Check 328 nexfil sites for handle presence."""
    handle = seed.split("@")[0] if "@" in seed else seed
    handle = handle.strip().lstrip("@")
    if len(handle) < 3:
        return ModuleResult(skipped="nexfil: handle too short")

    sites = _load_sites()
    if not sites:
        return ModuleResult(skipped="nexfil: not installed or db missing")

    semaphore = asyncio.Semaphore(20)
    findings = []

    async def check(site: dict) -> None:
        url_tpl = site.get("url", "")
        if not url_tpl:
            return
        url = url_tpl.replace("{}", handle)
        try:
            async with semaphore:
                resp = await client.get(url, timeout=7.0)
            if resp.status_code == 200:
                # Basic false-positive filter: some sites 200 everything
                body = resp.text
                test_str = site.get("test")
                if test_str and test_str not in body:
                    return
                # Extract platform from URL
                from urllib.parse import urlsplit
                host = (urlsplit(url).hostname or "").lstrip("www.")
                platform = host.split(".")[0] if "." in host else host
                findings.append(Finding(
                    kind="account", source="nexfil",
                    title=platform + ": " + handle,
                    url=url, snippet="nexfil: " + url[:60],
                    evidence="body_named", tier=3,
                    data={"platform": platform, "class": "account"}
                ))
        except Exception:
            pass

    tasks = [check(s) for s in sites]
    try:
        await asyncio.gather(*tasks, return_exceptions=True)
    except Exception:
        pass

    return ModuleResult(findings=findings)
