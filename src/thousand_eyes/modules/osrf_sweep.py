"""OSRFramework username sweep — 167 unique platforms (music, dating, forums, niche).

Loads all Platform wrappers that have a keyless usufy mode, checks the username
against each by fetching the profile URL and testing for not-found text.
"""
from __future__ import annotations

import asyncio
import importlib
import os
import re
import sys
from typing import NamedTuple

from ..http import Client
from ..models import Finding, ModuleResult

_CONCURRENCY = 20
_TIMEOUT = 8.0


class _Plat(NamedTuple):
    name: str
    url_tpl: str            # contains '<usufy>'
    not_found: list[str]


def _load_platforms() -> list[_Plat]:
    try:
        sys.path.insert(0, "")
        import osrframework.wrappers
        wrappers_dir = os.path.dirname(osrframework.wrappers.__file__)
    except ImportError:
        return []

    out: list[_Plat] = []
    for fname in sorted(os.listdir(wrappers_dir)):
        if not fname.endswith(".py") or fname.startswith("_"):
            continue
        mod_name = "osrframework.wrappers." + fname[:-3]
        try:
            mod = importlib.import_module(mod_name)
        except Exception:
            continue
        for attr in dir(mod):
            if attr.startswith("_"):
                continue
            cls = getattr(mod, attr, None)
            if cls is None or not isinstance(cls, type):
                continue
            # Must be a subclass with isValidMode (the Platform children)
            if not hasattr(cls, "__bases__") or not any(
                b.__name__ == "Platform" for b in cls.__bases__
            ):
                continue
            try:
                obj = cls()
                if not obj.isValidMode.get("usufy"):
                    break
                if obj.needsCredentials.get("usufy"):
                    break
                url = obj.url.get("usufy", "")
                if not url or "<usufy>" not in url:
                    break
                nf = list(obj.notFoundText.get("usufy") or [])
                out.append(_Plat(obj.platformName, url, nf))
            except Exception:
                pass
            break  # only first matching class per module
    return out


_PLATFORMS: list[_Plat] | None = None


def _get_platforms() -> list[_Plat]:
    global _PLATFORMS
    if _PLATFORMS is None:
        _PLATFORMS = _load_platforms()
    return _PLATFORMS


async def _check(client: Client, plat: _Plat, username: str) -> Finding | None:
    url = plat.url_tpl.replace("<usufy>", username)
    try:
        resp = await client.get(url, timeout=_TIMEOUT, allow_redirects=True)
    except Exception:
        return None
    if resp.status_code not in (200, 203):
        return None
    body = ""
    try:
        body = resp.text
    except Exception:
        try:
            body = resp.content.decode("utf-8", errors="replace")
        except Exception:
            return None
    # presence of any not-found marker → no account
    for marker in plat.not_found:
        if marker.lower() in body.lower():
            return None
    # basic sanity: body must mention the username somewhere
    if username.lower() not in body.lower():
        return None
    return Finding(
        kind="account",
        source=plat.name,
        title=plat.name + ": " + username,
        url=url,
        snippet="osrframework: found (not-found markers absent, username in body)",
        evidence="handle_only",
        tier=2,
        data={"platform": plat.name, "class": "account", "value": username,
              "from": "osrf_sweep"},
    )


async def osrf_sweep(client: Client, seed: str) -> ModuleResult:
    username = (seed.split("@")[0] if "@" in seed else seed).strip().lstrip("@")
    if len(username) < 2:
        return ModuleResult(skipped="osrf_sweep: username too short")
    platforms = _get_platforms()
    if not platforms:
        return ModuleResult(skipped="osrf_sweep: osrframework not installed")

    sem = asyncio.Semaphore(_CONCURRENCY)
    findings: list[Finding] = []
    errors: list[str] = []

    async def _run(plat: _Plat) -> None:
        async with sem:
            try:
                f = await _check(client, plat, username)
                if f:
                    findings.append(f)
            except Exception as exc:
                errors.append(plat.name + ": " + str(exc)[:60])

    await asyncio.gather(*[_run(p) for p in platforms])
    return ModuleResult(
        findings=findings,
        error=("; ".join(errors[:5]) if errors else None),
    )
