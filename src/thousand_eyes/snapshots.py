"""Scrub Map - temporal diffing.

Every run stores a fingerprint of what it saw. The next run diffs against it,
so the report can say what APPEARED and what VANISHED since last time:
deleted accounts, rewritten profiles, new breaches. What someone scrubbed,
and when, is the most useful thing a footprint audit can hand back.
"""

from __future__ import annotations

import json
import os
import time

from .models import Finding


def _path(seed: str) -> str:
    safe = "".join(c if c.isalnum() or c in "-._@" else "_" for c in seed)[:80]
    return os.path.join(os.path.expanduser("~"), ".thousand-eyes", "snapshots", safe + ".json")


def _key(f: Finding) -> str:
    return f.source + "|" + (f.title or "").strip().lower()


def load(seed: str) -> dict:
    try:
        with open(_path(seed), encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def save(seed: str, findings: list, modules=None) -> None:
    p = _path(seed)
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            json.dump({
                "saved": time.time(),
                "modules": sorted(modules) if modules else None,
                "items": {_key(f): {"title": f.title, "source": f.source, "url": f.url, "kind": f.kind}
                          for f in findings},
            }, fh, indent=1)
    except Exception:
        pass


def diff(seed: str, findings: list, modules=None) -> list[Finding]:
    """Return TIMELINE findings describing change since the stored snapshot.

    A diff is only meaningful between runs that tested the same modules. A
    partial run (--only X) against a full snapshot would otherwise report every
    other module's findings as "vanished", which is a fabricated claim.
    """
    prev = load(seed)
    if not prev:
        save(seed, findings, modules)
        return []
    prev_modules = prev.get("modules")
    if modules and prev_modules and sorted(modules) != list(prev_modules):
        save(seed, findings, modules)
        return [Finding(
            kind="signal", source="scrub-map", title="timeline reset (module set changed)",
            url="", snippet="previous snapshot covered " + str(len(prev_modules)) +
                            " modules, this run covered " + str(len(modules)) +
                            " - no add/remove claims are made across incomparable runs",
            tier=3, data={"class": "scrub", "change": "reset"})]
    before = prev.get("items") or {}
    now = {_key(f): f for f in findings}
    out: list[Finding] = []
    for k, item in before.items():
        if k not in now:
            out.append(Finding(
                kind="signal", source="scrub-map",
                title="VANISHED since last run: " + str(item.get("title"))[:80],
                url=str(item.get("url") or ""),
                snippet="present in snapshot of " + time.strftime("%Y-%m-%d %H:%M", time.localtime(prev.get("saved", 0))) +
                        ", absent now — account deleted, hidden, or renamed",
                tier=1, data={"class": "scrub", "change": "removed"}))
    for k, f in now.items():
        if k not in before:
            out.append(Finding(
                kind="signal", source="scrub-map",
                title="NEW since last run: " + str(f.title)[:80], url=f.url,
                snippet="not in the previous snapshot — newly created or newly exposed",
                tier=2, data={"class": "scrub", "change": "added"}))
    save(seed, findings, modules)
    return out
