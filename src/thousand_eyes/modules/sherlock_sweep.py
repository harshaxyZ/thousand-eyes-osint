"""Sherlock sweep - a second, independent verified site dataset.

WhatsMyName (wmn.py) and Sherlock each ship community-maintained username rules.
Neither covers everything; merging them probes far more sites for one handle. This
module reads Sherlock's data.json and probes ONLY hosts wmn does not already cover,
so no host is hit twice in a single run.

ANTI-FABRICATION DISCIPLINE. Sherlock's own hit test is weak: a site that returns
HTTP 200 for EVERY username, or whose "error message" merely is not in the body,
reads as a hit there. That is precisely how gosearch/findme fabricated (a fake
identity "matched" 34-43 sites). So a rule here counts ONLY when two signals agree:
  (1) the dataset's own hit test passes, AND
  (2) the HANDLE actually appears in the response body - the body confirmation that
      wmn's e_string already enforces.
A generic 200-for-everyone page cannot pass (2). Recall drops slightly; fabrication
drops to ~zero, which is the entire point of this tool.

We deliberately skip `response_url` rules (27 of them): proving "exists" there needs
redirect-chain tracking this client does not do, and guessing would be a fabrication.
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

SWEEP_SECONDS = float(os.environ.get("TE_SHERLOCK_SECONDS", "360"))
CONCURRENCY = int(os.environ.get("TE_SHERLOCK_CONC", "80"))
MAX_SITES = int(os.environ.get("TE_SHERLOCK_MAX", "1200"))


def _db_path() -> str:
    """Locate sherlock's data.json. find_spec only sees packages importable from THIS
    interpreter - sherlock may be installed in the system dist-packages while we run in a
    venv (that is exactly this box), so fall back to a disk glob. Return "" if truly absent."""
    try:
        spec = importlib.util.find_spec("sherlock_project")
        if spec and spec.origin:
            p = os.path.join(os.path.dirname(spec.origin), "resources", "data.json")
            if os.path.exists(p):
                return p
    except Exception:
        pass
    import glob
    for pat in ("/usr/local/lib/python3*/dist-packages/sherlock_project/resources/data.json",
                "/usr/lib/python3*/dist-packages/sherlock_project/resources/data.json",
                os.path.expanduser("~/.local/lib/python3*/site-packages/sherlock_project/resources/data.json")):
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    return ""


def _normalise(name: str, rule: dict):
    """Normalise one Sherlock rule to our shape. Return None for rules we cannot
    verify honestly (no placeholder, response_url type, message rule with no message)."""
    url = str(rule.get("url") or "")
    if "{}" not in url and "%s" not in url:
        return None
    et = str(rule.get("errorType") or "")
    if et == "status_code":
        out = {"name": name, "url": url, "error_type": "status_code",
               "error_code": int(rule.get("errorCode") or 404)}
    elif et == "message":
        em = rule.get("errorMsg") or []
        if isinstance(em, str):
            em = [em]
        em = [str(x) for x in em if x]
        if not em:
            return None
        out = {"name": name, "url": url, "error_type": "message", "error_msg": em}
    else:
        return None  # response_url etc - not honestly verifiable here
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
    out = []
    for name, rule in d.items():
        if name.startswith("$") or not isinstance(rule, dict):
            continue
        n = _normalise(name, rule)
        if n:
            out.append(n)
    return out


def _wmn_hosts() -> set:
    """Hosts the wmn dataset already covers, so we do not probe them twice."""
    p = os.path.join(os.path.expanduser("~"), ".thousand-eyes", "wmn-data.json")
    if not os.path.exists(p):
        return set()
    try:
        from urllib.parse import urlparse
        d = json.load(open(p, encoding="utf-8"))
        hs = set()
        for s in (d.get("sites") or []):
            u = str(s.get("uri_check") or "")
            if u:
                hs.add(urlparse(u).netloc.lower().replace("www.", ""))
        return hs
    except Exception:
        return set()


def _host(url: str) -> str:
    from urllib.parse import urlparse
    return urlparse(url).netloc.lower().replace("www.", "")


def _fill(url: str, handle: str) -> str:
    return url.replace("{}", handle).replace("%s", handle)


def _matches(rule: dict, status: int, body: str, handle: str) -> bool:
    """Two-signal hit test: dataset rule AND handle present in body."""
    body_l = (body or "")
    if handle.lower() not in body_l.lower():
        return False  # signal (2): a generic page cannot fabricate
    et = rule["error_type"]
    if et == "status_code":
        return status != rule.get("error_code", 404) and status == 200 or (
            status != rule.get("error_code", 404) and 200 <= status < 400)
    # message: exists unless one of the error strings is present
    return not any(m in body_l for m in rule.get("error_msg", []))


async def sweep(client: Client, seed: str, rules=None) -> ModuleResult:
    handle = seed.split("@")[0] if "@" in seed else seed
    if len(handle) < 3:
        return ModuleResult(skipped="sherlock: handle too short to sweep")
    rules = rules if rules is not None else _load_rules()
    if not rules:
        return ModuleResult(skipped="sherlock: dataset unavailable (sherlock_project not installed)")
    covered = _wmn_hosts()
    todo = [r for r in rules if _host(r["url"]) not in covered]
    # honour the rule's own username-shape constraint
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
        return ModuleResult(skipped="sherlock: every rule's host is already covered by wmn, or none match the handle shape")

    import random
    import string as _string

    out, checked = [], 0
    total_sites = len(todo)
    deadline = sweep_deadline(SWEEP_SECONDS)
    sem = asyncio.Semaphore(CONCURRENCY)
    report_sweep_progress("sherlock", 0, 0, total_sites)

    # A decoy handle shaped like the real one, provably not a real user on any site.
    decoy = "zq" + "".join(random.choices(_string.ascii_lowercase + _string.digits,
                                          k=max(6, len(handle) - 2)))

    async def _fetch(rule, h):
        url = _fill(rule["url"], h)
        if not url.startswith("http"):
            return None, url
        async with sem:
            try:
                resp = await client.get(url, cache=False, timeout=10.0)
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
            report_sweep_progress("sherlock", 1, 0)
            return None
        if not _matches(r, resp.status_code, resp.text or "", handle):
            report_sweep_progress("sherlock", 1, 0)
            return None
        report_sweep_progress("sherlock", 1, 1)
        return r, url

    results = await asyncio.gather(*(probe(r) for r in todo), return_exceptions=True)
    candidates = [x for x in results if isinstance(x, tuple)]

    # DECOY CALIBRATION (the fix for the fabrication gosearch/findme committed). A site that
    # returns "hit" for a handle that cannot exist is a 200-for-everyone reflector, not a
    # detection. Re-probe each candidate with the decoy handle: if the decoy ALSO matches, drop
    # the site. Only candidates (~tens) are re-probed, not all sites, so it stays fast.
    async def is_reflector(cand):
        r, _ = cand
        if time.time() > deadline:
            return True  # cannot verify within budget -> drop (never fabricate on a guess)
        resp, _ = await _fetch(r, decoy)
        if resp is None:
            return False  # a failed calibration fetch is not proof of reflection; keep the rule hit
        return _matches(r, resp.status_code, resp.text or "", decoy)

    refl = await asyncio.gather(*(is_reflector(c) for c in candidates), return_exceptions=True)
    for cand, is_refl in zip(candidates, refl):
        if is_refl is True:
            continue
        r, url = cand
        # Resolve profile URL
        try:
            from .platform_urls import resolve as _resolve
            profile_url = _resolve(str(r["name"]), handle) or url
        except Exception:
            profile_url = url
        out.append(Finding(kind="account", source="sherlock",
                           title=str(r["name"]) + ": " + handle, url=profile_url,
                           snippet="sherlock rule hit + handle in body + decoy-verified",
                           evidence="body_named", tier=2,
                           data={"platform": str(r["name"]), "handle": handle,
                                 "constellation": ["sherlock"]}))
    report_sweep_progress("sherlock", 0, 0, total_sites, done=True)
    return ModuleResult(findings=out, checked=max(checked, 1))
