"""Thousand Eyes - evidence model.

Two hard rules, encoded in types:
  1. A finding exists because a response body said so: source + url + snippet.
  2. Nothing is deleted for being inconvenient - it is confirmed, or it carries
     the reason it could not be.
"""

from __future__ import annotations

import contextvars
import hashlib
import json
import time
from dataclasses import dataclass, field, asdict
from typing import Any

# The engine publishes each module's wall-clock grant here before invoking it;
# a self-deadline sweep takes min(its own budget, grant - margin) so a clamped
# module RETURNS its partial counts instead of being killed at the boundary.
_GRANT = contextvars.ContextVar("te_sweep_grant", default=0.0)

# Optional sweep progress callback: (sweep_name, checked_delta, found_delta, total) -> None
# Set by the engine so sweep modules can report live progress without import loops.
_SWEEP_PROGRESS = contextvars.ContextVar("te_sweep_progress", default=None)


def report_sweep_progress(sweep_name: str, checked: int = 1, found: int = 0,
                          total: int = 0, done: bool = False):
    """Call from inside a sweep probe to push live progress to the TUI."""
    cb = _SWEEP_PROGRESS.get()
    if cb is not None:
        try:
            cb(sweep_name, checked, found, total, done)
        except Exception:
            pass


def publish_grant(deadline: float):
    """Engine-side: publish the moment this module must stop. Returns the token."""
    return _GRANT.set(deadline)


def sweep_deadline(seconds: float) -> float:
    """Sweep-side: the moment to self-stop. Outside an engine run (no grant)
    this is simply now + seconds; inside, the grant caps it with a 3s margin
    so the module finishes its decoy calibration and reports honestly."""
    now = time.time()
    g = _GRANT.get()
    if g - now > 3.0:
        return min(now + seconds, g - 3.0)
    return now + seconds

EVIDENCE_WEIGHT = {
    "body_named": 0.95,
    "pgp_uid": 0.90,
    "record": 0.88,
    "pHash": 0.85,
    "bio_link": 0.80,
    "co_activity": 0.72,
    "handle_only": 0.35,
}


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


@dataclass
class Finding:
    kind: str
    source: str
    title: str
    url: str = ""
    snippet: str = ""
    confidence: float = 1.0
    evidence: str = "body_named"
    seed: str = ""
    data: dict = field(default_factory=dict)
    tier: int = 2
    ts: float = field(default_factory=time.time)
    status: int | None = None

    def key(self) -> tuple:
        return (self.kind, (self.title or "").strip().lower(), (self.url or "").strip().lower())

    def digest(self) -> str:
        return sha256(self.source + "|" + self.url + "|" + self.snippet + "|" + self.title)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["sha256"] = self.digest()
        return d


@dataclass
class ModuleResult:
    findings: list = field(default_factory=list)
    error: str | None = None
    skipped: str | None = None
    checked: int = 1

    def ok(self) -> bool:
        return self.error is None and self.skipped is None


@dataclass
class Node:
    type: str
    value: str
    depth: int = 0
    parent: str = ""
    source: str = ""

    def key(self) -> tuple:
        return (self.type, self.value.strip().lower())


def truth_score(classes) -> float:
    """Noisy-OR over INDEPENDENT evidence classes. Repeated instances of the SAME
    class are ONE observation, not N proofs: 39 accounts sharing one handle is a
    single handle-reuse signal, not 39 independent confirmations. Without dedup the
    score falsely converges to 1.0 (seen live: wmn size=39 truth=1.0 evidence=handle_only,
    contradicting this file's own doctrine that handle reuse is 'a candidate (0.35),
    not a proof'). Dedupe first so a big cluster of one weak class stays weak."""
    miss = 1.0
    for c in set(classes):
        miss *= 1.0 - EVIDENCE_WEIGHT.get(c, 0.3)
    return round(1.0 - miss, 3)


def dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1, default=str)
