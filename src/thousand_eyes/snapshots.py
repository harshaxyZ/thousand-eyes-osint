"""Scrub Map - temporal diffing.

Every run stores a fingerprint of what it saw. The next run diffs against it
so the report can say what APPEARED and what VANISHED since last time:
deleted accounts, rewritten profiles, new breaches.

THE HONESTY RULE (v18): a "VANISHED" claim is only made when the source
actually re-checked that identifier this run. A scheduler change or shortened
sweep silently stops asking a platform - the account did not delete itself,
the METHOD changed. Reporting that as "VANISHED" is the tool describing its
own instrumentation as a fact about the subject.

Fix: every snapshot stores which (source, identifier_seed) pairs were covered
by this run. A removal is only reported when both runs covered that source+seed.
"""

from __future__ import annotations

import json
import os
import time

from .models import Finding

SNAPSHOT_VERSION = 2


def _path(seed: str) -> str:
    safe = "".join(c if c.isalnum() or c in "-._@" else "_" for c in seed)[:80]
    return os.path.join(os.path.expanduser("~"), ".thousand-eyes", "snapshots", safe + ".json")


def _key(f: Finding) -> str:
    """Identity key: source + identifier seed + what was claimed."""
    return (f.source or "?") + "|" + (f.seed or "").strip().lower() + "|" + (f.title or "").strip().lower()


def _cov_key(f: Finding) -> str:
    """Coverage key: which source checked which identifier this run."""
    return (f.source or "?") + "|" + (f.seed or "").strip().lower()


def load(seed: str) -> dict:
    try:
        with open(_path(seed), encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def save(seed: str, findings: list, modules=None, covered_sources: set = None) -> None:
    p = _path(seed)
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        # Build coverage set from findings if not explicitly passed
        if covered_sources is None:
            covered_sources = {_cov_key(f) for f in findings}
        with open(p, "w", encoding="utf-8") as fh:
            json.dump({
                "version": SNAPSHOT_VERSION,
                "saved": time.time(),
                "modules": sorted(modules) if modules else None,
                "covered": sorted(covered_sources),
                "items": {
                    _key(f): {
                        "title": f.title,
                        "source": f.source,
                        "url": f.url,
                        "kind": f.kind,
                        "seed": f.seed,
                    }
                    for f in findings
                },
            }, fh, indent=1)
    except Exception:
        pass


def diff(seed: str, findings: list, modules=None, covered_sources: set = None) -> list:
    """Return TIMELINE findings describing change since the stored snapshot.

    VANISHED is only reported when the source+seed was covered in BOTH runs.
    NEW is always reported (a new hit needs no prior coverage to be meaningful).
    """
    if covered_sources is None:
        covered_sources = {_cov_key(f) for f in findings}

    prev = load(seed)
    if not prev:
        save(seed, findings, modules, covered_sources)
        return []

    before = prev.get("items") or {}
    prev_covered = set(prev.get("covered") or [])

    # v1 snapshots had no coverage info - fall back to module-list comparison
    # to avoid flooding with false VANISHEDs on first run after the upgrade
    if prev.get("version", 1) < SNAPSHOT_VERSION and not prev_covered:
        prev_modules = prev.get("modules")
        if modules and prev_modules and sorted(modules) != list(prev_modules):
            save(seed, findings, modules, covered_sources)
            return [Finding(
                kind="signal", source="scrub-map",
                title="timeline reset (snapshot upgraded to v2)",
                url="",
                snippet="snapshot upgraded to per-source coverage tracking; "
                        "re-baselining now - no add/remove claims this run",
                tier=3, data={"class": "scrub", "change": "reset"})]

    now = {_key(f): f for f in findings}
    out = []
    prev_ts = time.strftime("%Y-%m-%d", time.localtime(prev.get("saved", 0)))

    for k, item in before.items():
        if k in now:
            continue
        # Only claim VANISHED if this source+seed was actually re-checked
        item_cov = (item.get("source") or "?") + "|" + (item.get("seed") or "").strip().lower()
        if item_cov not in covered_sources:
            # Source was not re-probed - absence is about method, not the subject
            continue
        out.append(Finding(
            kind="signal", source="scrub-map",
            title="VANISHED since last run: " + str(item.get("title") or "")[:80],
            url=str(item.get("url") or ""),
            snippet="present on " + prev_ts + ", absent now - deleted, hidden or renamed",
            tier=1,
            data={"class": "scrub", "change": "removed",
                  "source": item.get("source"), "seed": item.get("seed")}))

    for k, f in now.items():
        if k not in before:
            out.append(Finding(
                kind="signal", source="scrub-map",
                title="NEW since last run: " + str(f.title or "")[:80],
                url=f.url or "",
                snippet="not in snapshot of " + prev_ts + " - newly created or newly exposed",
                tier=2,
                data={"class": "scrub", "change": "added",
                      "source": f.source, "seed": f.seed}))

    save(seed, findings, modules, covered_sources)
    return out
