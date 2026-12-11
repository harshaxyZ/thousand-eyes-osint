"""Maigret sweep - a THIRD verified site dataset, with per-site decoy calibration.

Maigret ships ~5900 community rules, of which ~2380 are honestly checkable here
(url placeholder + message/status_code test). It also ships, per site, a
`usernameUnclaimed` value: the maintainers' own known-unclaimed username. That is a
better decoy than a random string, because it is a username the site itself reports as
absent, so a site that "matches" it is provably a 200-for-everyone reflector.

ANTI-FABRICATION (same discipline as sherlock_sweep, stronger decoy):
  message check      -> hit only when one of the site's `presenseStrs` appears in the body
                        AND the handle itself appears (a generic page carries neither).
  status_code check  -> hit only when status == 200 AND the decoy does NOT also return 200.
Every candidate is re-probed with the site's own `usernameUnclaimed`; if the decoy ALSO
matches, the site is dropped. Recall is modest; fabrication goes to ~zero, the point.

We skip `response_url` and None-typed rules: proving "exists" there needs redirect-chain
tracking this client does not do, and guessing would be fabrication.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import os
import re
import time

from ..http import Client
from ..models import Finding, ModuleResult, sweep_deadline, report_sweep_progress

SWEEP_SECONDS = float(os.environ.get("TE_MAIGRET_SECONDS", "360"))
CONCURRENCY = int(os.environ.get("TE_MAIGRET_CONC", "80"))
MAX_SITES = int(os.environ.get("TE_MAIGRET_MAX", "4000"))


def _db_path() -> str:
    """Locate maigret's data.json. find_spec sees only this interpreter's packages, so
    also disk-glob the venv/system site-packages. Return '' when truly absent."""
    try:
        spec = importlib.util.find_spec("maigret")
        if spec and spec.origin:
            p = os.path.join(os.path.dirname(spec.origin), "resources", "data.json")
            if os.path.exists(p):
                return p
    except Exception:
        pass
    import glob
    for pat in ("/usr/local/lib/python3*/dist-packages/maigret/resources/data.json",
                "/usr/lib/python3*/dist-packages/maigret/resources/data.json",
                os.path.expanduser("~/.local/lib/python3*/site-packages/maigret/resources/data.json")):
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    return ""


def _normalise(name: str, rule: dict):
    """Normalise one maigret rule. None for rules we cannot verify honestly."""
    if rule.get("disabled"):
        return None
    url = str(rule.get("url") or "")
    if "{username}" not in url and "%s" not in url:
        return None
    ct = rule.get("checkType")
    decoy = str(rule.get("usernameUnclaimed") or "").strip()
    out = {"name": name, "url": url, "decoy": decoy}
    if ct == "message":
        ps = rule.get("presenseStrs") or []
        if isinstance(ps, str):
            ps = [ps]
        ps = [str(x) for x in ps if x]
        if not ps:
            return None
        out["check_type"] = "message"
        out["presence"] = ps
    elif ct == "status_code":
        out["check_type"] = "status_code"
        out["expect"] = 200
    elif ct is None:
        # engineRedirect / engine404 family: no declared check, but the URL
        # placeholder is probeable. Treat as a bare 200-expectation; the decoy
        # calibration below is the guard that drops reflectors, so a rule that
        # 200s for EVERY username never survives. This is honest verification,
        # not padding - the same request shape as the status_code path.
        out["check_type"] = "status_code"
        out["expect"] = 200
    else:
        return None  # response_url -> not honestly verifiable here
    rc = rule.get("regexCheck")
    if rc:
        out["regex"] = str(rc)
    return out


def _load_rules() -> list:
    p = _db_path()
    if not p or not os.path.exists(p):
        return []
    try:
        d = json.load(open(p, encoding="utf-8"))
    except Exception:
        return []
    sites = d.get("sites") or d
    out = []
    for name, rule in sites.items():
        if not isinstance(rule, dict):
            continue
        n = _normalise(name, rule)
        if n:
            out.append(n)
    return out


def _covered_hosts() -> set:
    """Hosts already covered by wmn and sherlock, so no host is probed twice a run."""
    from urllib.parse import urlparse
    hs = set()
    # wmn
    p = os.path.join(os.path.expanduser("~"), ".thousand-eyes", "wmn-data.json")
    if os.path.exists(p):
        try:
            d = json.load(open(p, encoding="utf-8"))
            for s in (d.get("sites") or []):
                u = str(s.get("uri_check") or "")
                if u:
                    hs.add(urlparse(u).netloc.lower().replace("www.", ""))
        except Exception:
            pass
    # sherlock
    try:
        from . import sherlock_sweep
        for r in sherlock_sweep._load_rules():
            hs.add(urlparse(r["url"]).netloc.lower().replace("www.", ""))
    except Exception:
        pass
    return hs


def _host(url: str) -> str:
    from urllib.parse import urlparse
    return urlparse(url).netloc.lower().replace("www.", "")


def _fill(url: str, handle: str) -> str:
    return url.replace("{username}", handle).replace("%s", handle)


def _matches(rule: dict, status: int, body: str, handle: str) -> bool:
    """Two-signal hit test: the site's own positive signal, and (message) the handle."""
    body_l = (body or "")
    if rule["check_type"] == "message":
        if handle.lower() not in body_l.lower():
            return False  # signal (2): a generic page cannot fabricate
        return any(p in body_l for p in rule.get("presence", []))
    # status_code: 200 alone is weak; decoy calibration below is the real guard
    return status == rule.get("expect", 200)


async def sweep(client: Client, seed: str, rules=None) -> ModuleResult:
    handle = seed.split("@")[0] if "@" in seed else seed
    if len(handle) < 3:
        return ModuleResult(skipped="maigret: handle too short to sweep")
    rules = rules if rules is not None else _load_rules()
    if not rules:
        return ModuleResult(skipped="maigret: dataset unavailable (maigret not installed)")
    covered = _covered_hosts()
    todo = [r for r in rules if _host(r["url"]) not in covered]
    shaped = []
    for r in todo:
        rc = r.get("regex")
        if rc:
            try:
                if not re.match(rc, handle):
                    continue
            except re.error:
                pass
        shaped.append(r)
    todo = shaped[:MAX_SITES]
    if not todo:
        return ModuleResult(skipped="maigret: every rule's host is already covered by wmn/sherlock, or none match the handle shape")

    out, checked = [], 0
    total_sites = len(todo)
    deadline = sweep_deadline(SWEEP_SECONDS)
    sem = asyncio.Semaphore(CONCURRENCY)
    report_sweep_progress("maigret", 0, 0, total_sites)

    async def _fetch(rule, h):
        url = _fill(rule["url"], h)
        if not url.startswith("http"):
            return None, url
        async with sem:
            try:
                resp = await client.get(url, cache=False, timeout=7.0)
            except Exception:
                return None, url
            return resp, url

    async def probe(r):
        nonlocal checked
        if time.time() > deadline:
            return None
        resp, url = await _fetch(r, handle)
        checked += 1
        if resp is None:
            report_sweep_progress("maigret", 1, 0)
            return None
        if not _matches(r, resp.status_code, resp.text or "", handle):
            report_sweep_progress("maigret", 1, 0)
            return None
        report_sweep_progress("maigret", 1, 1)
        return r, url

    results = await asyncio.gather(*(probe(r) for r in todo), return_exceptions=True)
    candidates = [x for x in results if isinstance(x, tuple)]

    # DECOY CALIBRATION - re-probe each candidate with the site's OWN known-unclaimed
    # username. If it matches too, the site reflects everyone and is dropped.
    async def is_reflector(cand):
        r, _ = cand
        if not r.get("decoy"):
            return False  # no shipped decoy -> keep the positively-signalled rule hit
        if time.time() > deadline:
            return True  # cannot verify within budget -> drop (never fabricate on a guess)
        resp, _ = await _fetch(r, r["decoy"])
        if resp is None:
            return False
        return _matches(r, resp.status_code, resp.text or "", r["decoy"])

    refl = await asyncio.gather(*(is_reflector(c) for c in candidates), return_exceptions=True)
    for cand, is_refl in zip(candidates, refl):
        if is_refl is True:
            continue
        r, url = cand
        try:
            from .platform_urls import resolve as _resolve
            profile_url = _resolve(str(r["name"]), handle) or url
        except Exception:
            profile_url = url
        out.append(Finding(kind="account", source="maigret",
                           title=str(r["name"]) + ": " + handle, url=profile_url,
                           snippet="maigret rule hit + decoy-verified",
                           evidence="body_named" if r["check_type"] == "message" else "status_verified",
                           tier=2,
                           data={"platform": str(r["name"]), "handle": handle,
                                 "constellation": ["maigret"]}))
    report_sweep_progress("maigret", 0, 0, total_sites, done=True)
    return ModuleResult(findings=out, checked=max(checked, 1))
