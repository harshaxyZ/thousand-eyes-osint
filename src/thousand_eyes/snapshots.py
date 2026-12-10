"""Scrub Map - temporal diffing.

Every run stores a fingerprint of what it saw. The next run diffs against it
so the report can say what APPEARED and what VANISHED since last time:
deleted accounts, rewritten profiles, new breaches.

THE HONESTY RULE (v18): a "VANISHED" claim is only made when the source
actually re-checked that identifier this run. A scheduler change or shortened
sweep silently stops asking a platform - the account did not delete itself,
the METHOD changed. Reporting that as "VANISHED" is the tool describing its
own instrumentation as a fact about the subject.

v19 adds the second half of that rule: two runs are only compared when they
are COMPARABLE. Same module set, and no smaller a budget. A 45s --quick run
after a 900s --deep run probes a fraction of the hosts, so every account the
short run did not reach would have read as "VANISHED" - a false claim about
the subject produced entirely by the budget. When the runs are not comparable
the snapshot is re-baselined silently: no add/remove claims, no drama.
"""

from __future__ import annotations

import json
import os
import time

from .models import Finding

SNAPSHOT_VERSION = 3

# How much smaller a run's budget may be and still count as "the same
# instrument". Below this the sweeps are starved (measured: v16 lost maigret
# entirely at a 600s budget vs 900s) and absence stops meaning anything.
BUDGET_FLOOR_RATIO = 0.75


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


def save(seed: str, findings: list, modules=None, covered_sources: set = None,
         budget: float = None) -> None:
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
                "budget": budget,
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


def comparable(prev: dict, modules=None, budget: float = None) -> bool:
    """Were the two runs made with the same instrument?

    Same module set AND no smaller a budget. Anything else means a source that
    answered last time may simply not have been asked this time, so a removal
    would be a claim about our own configuration, not about the subject.
    """
    if not prev:
        return False
    if prev.get("version") != SNAPSHOT_VERSION:
        # An older snapshot has no budget/coverage contract to compare against.
        return False
    prev_modules = prev.get("modules")
    if modules and prev_modules and sorted(modules) != list(prev_modules):
        return False
    prev_budget = prev.get("budget")
    if budget is not None and prev_budget is not None:
        try:
            if float(budget) < BUDGET_FLOOR_RATIO * float(prev_budget):
                return False
        except (TypeError, ValueError):
            return False
    return True


def diff(seed: str, findings: list, modules=None, covered_sources: set = None,
         budget: float = None) -> list:
    """Return TIMELINE findings describing change since the stored snapshot.

    VANISHED is only reported when the source+seed was covered in BOTH runs and
    the two runs are comparable (same module set, no smaller budget).
    NEW is always reported (a new hit needs no prior coverage to be meaningful).
    """
    if covered_sources is None:
        covered_sources = {_cov_key(f) for f in findings}

    prev = load(seed)
    if not prev:
        save(seed, findings, modules, covered_sources, budget)
        return []

    # Incomparable run (different module set, a smaller budget, or an older
    # snapshot format): re-baseline SILENTLY. A "reset" entry here would be a
    # note about our instrumentation, and on a run with nothing to compare it is
    # just noise - the honest thing is to say nothing about the subject at all.
    if not comparable(prev, modules, budget):
        save(seed, findings, modules, covered_sources, budget)
        return []

    before = prev.get("items") or {}
    prev_covered = set(prev.get("covered") or [])

    now = {_key(f): f for f in findings}
    out = []
    prev_ts = time.strftime("%Y-%m-%d", time.localtime(prev.get("saved", 0)))

    for k, item in before.items():
        if k in now:
            continue
        # Only claim VANISHED if this source+seed was actually re-checked, then
        # AND now. Coverage last run is what makes the "was present" half real.
        item_cov = (item.get("source") or "?") + "|" + (item.get("seed") or "").strip().lower()
        if item_cov not in covered_sources or item_cov not in prev_covered:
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

    save(seed, findings, modules, covered_sources, budget)
    return out
