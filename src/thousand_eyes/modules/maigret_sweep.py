"""Maigret sweep arm — 11,000+ site username presence check.

Maigret's database has 11,071 sites with three detection modes:
  - message: check for presenseStrs / absenceStrs in body
  - status_code: 200 = found, 404 = not found
  - response_url: check for redirect target URL patterns

Standard run: top 1,500 by rank priority (social + coding + gaming)
Deep run: all 11,071 sites

Combined with WMN (691) + Sherlock (482) + social-analyzer (300):
  Standard: ~2,973 unique site checks
  Deep (--deep flag): ~12,000+ site checks
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import NamedTuple

from ..http import Client, describe
from ..models import Finding, ModuleResult

_DB: list | None = None

# Priority tag order: social first, then coding, then gaming, then forum
_TAG_PRIORITY = {
    "social": 100, "coding": 90, "gaming": 80, "tech": 70,
    "music": 60, "hobby": 50, "news": 45, "photo": 40,
    "forum": 30, "wiki": 20, "discussion": 10,
}


def _find_maigret_db() -> Path | None:
    try:
        import maigret, inspect, os
        p = Path(inspect.getfile(maigret)).parent
        db = p / "resources" / "data.json"
        if db.exists():
            return db
    except Exception:
        pass

    # Fallback: walk site-packages
    import site
    for sp in (site.getsitepackages() if hasattr(site, "getsitepackages") else []):
        candidate = Path(sp) / "maigret" / "resources" / "data.json"
        if candidate.exists():
            return candidate
    return None


def _load_db(limit: int = 1500) -> list:
    global _DB
    if _DB is not None:
        return _DB[:limit]

    path = _find_maigret_db()
    if not path:
        _DB = []
        return _DB

    try:
        raw = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        sites_dict = raw.get("sites", {}) if isinstance(raw, dict) else {}
        if not sites_dict and isinstance(raw, list):
            # Unexpected format
            _DB = []
            return _DB

        entries = []
        for name, info in sites_dict.items():
            url = info.get("url", "")
            if "{username}" not in url and "{USERNAME}" not in url.upper():
                continue
            check_type = info.get("checkType", "none")
            presence = info.get("presenseStrs", [])
            absence = info.get("absenceStrs", [])
            tags = info.get("tags", [])

            # Score by tag priority
            score = max((_TAG_PRIORITY.get(t.lower(), 0) for t in tags), default=0)

            entries.append({
                "name": name,
                "url": url.replace("{USERNAME}", "{username}"),
                "check_type": check_type,
                "presence": presence if isinstance(presence, list) else [presence],
                "absence": absence if isinstance(absence, list) else [absence],
                "tags": tags,
                "score": score,
            })

        # Sort: social/coding/gaming first, then alphabetical within tier
        entries.sort(key=lambda x: (-x["score"], x["name"].lower()))
        _DB = entries
    except Exception:
        _DB = []
    return _DB[:limit]


def _detect(body: str, status: int, entry: dict) -> bool | None:
    """Return True (found), False (not found), None (inconclusive)."""
    check_type = entry["check_type"]
    presence = entry["presence"]
    absence = entry["absence"]

    if check_type == "status_code":
        if status == 200:
            # Also check absence strings
            if absence:
                for a in absence:
                    if a and a in body:
                        return False
            return True
        if status == 404:
            return False
        return None

    if check_type == "message" or (presence or absence):
        if presence:
            for p in presence:
                if p and p in body:
                    return True
            return False
        if absence:
            if status != 200:
                return None
            for a in absence:
                if a and a in body:
                    return False
            return True

    # Default: 200 = likely exists
    if status == 200:
        return True
    if status == 404:
        return False
    return None


async def _check_site(client: Client, entry: dict, handle: str) -> Finding | None:
    url = entry["url"].replace("{username}", handle)
    try:
        resp = await client.get(url, timeout=8.0)
        result = _detect(resp.text, resp.status_code, entry)
        if result is True:
            from urllib.parse import urlsplit
            host = (urlsplit(url).hostname or "").lstrip("www.")
            platform = host.split(".")[0] if "." in host else host
            tags_str = ",".join(entry.get("tags", [])[:3])
            return Finding(
                kind="account", source="maigret",
                title=entry["name"] + ": " + handle,
                url=url,
                snippet="maigret [" + tags_str + "]: " + url[:60],
                evidence="body_named", tier=3,
                data={"platform": platform, "class": "account",
                      "category": tags_str, "maigret_name": entry["name"]}
            )
    except Exception:
        pass
    return None


async def maigret_sweep(client: Client, seed: str,
                        deep: bool = False) -> ModuleResult:
    """Sweep maigret's 11K-site database for the given handle."""
    handle = seed.split("@")[0] if "@" in seed else seed
    if len(handle) < 3:
        return ModuleResult(skipped="maigret: handle too short")

    limit = 11071 if deep else 3000
    entries = _load_db(limit)
    if not entries:
        return ModuleResult(skipped="maigret: database not found (pip install maigret)")

    semaphore = asyncio.Semaphore(25)
    findings: list[Finding] = []

    async def check(entry: dict) -> None:
        async with semaphore:
            f = await _check_site(client, entry, handle)
        if f:
            findings.append(f)

    tasks = [check(e) for e in entries]
    try:
        await asyncio.gather(*tasks, return_exceptions=True)
    except Exception:
        pass

    return ModuleResult(findings=findings)
