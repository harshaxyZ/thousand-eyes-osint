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
        # holehe returns a profile URL for some platforms
        url = str(r.get("profileUrl") or r.get("profile_url") or "")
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
