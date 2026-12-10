"""The state the progress view draws, and the arithmetic behind its clock.

The one rule here is that the estimate is measured, never assumed. An ETA is
computed from arms that have actually finished; before the first one finishes
there is no estimate, and the view says so instead of showing a number it made
up. A progress bar that lies is worse than no bar, because the reader stops
believing the findings too.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

# How many finished arms the view keeps in its recent list.
KEEP = 7

# After this long with no movement, the view says what it is waiting on instead
# of letting the bar sit still and look frozen.
STALL_SECONDS = 45.0


def fmt_duration(seconds: float) -> str:
    """3s / 1m 04s / 1h 02m - never a decimal, never a bare float."""
    try:
        sec = int(round(float(seconds)))
    except (TypeError, ValueError):
        return "--"
    if sec < 0:
        sec = 0
    if sec < 60:
        return str(sec) + "s"
    if sec < 3600:
        return str(sec // 60) + "m " + str(sec % 60).zfill(2) + "s"
    return str(sec // 3600) + "h " + str((sec % 3600) // 60).zfill(2) + "m"


@dataclass
class Worker:
    """One arm of the scan, as the view shows it: name, how it ended, what it found."""

    name: str
    status: str = "running"   # running | ok | error | skipped
    found: int = 0

    @property
    def mark(self) -> str:
        return {"ok": "ok", "error": "err", "skipped": "skip", "running": ".."}.get(self.status, "..")


@dataclass
class Progress:
    """Everything the progress view knows. Updated from the runner, read by the view."""

    total: int = 0
    done: int = 0
    findings: int = 0
    requests: int = 0
    current: str = ""
    stage: str = "starting"
    error: str = ""
    workers: list = field(default_factory=list)
    started: float = field(default_factory=time.monotonic)
    last_change: float = field(default_factory=time.monotonic)
    finished: bool = False

    # -- clock ---------------------------------------------------------------
    def elapsed(self) -> float:
        return max(0.0, time.monotonic() - self.started)

    def idle(self) -> float:
        """Seconds since anything last moved."""
        return max(0.0, time.monotonic() - self.last_change)

    def stalled(self) -> bool:
        """Nothing has moved for long enough that the reader deserves an answer."""
        return (not self.finished) and self.idle() >= STALL_SECONDS

    def percent(self) -> float:
        if self.total <= 0:
            return 0.0
        return max(0.0, min(100.0, 100.0 * self.done / self.total))

    def eta(self):
        """Seconds remaining, or None while nothing has finished.

        Measured: mean wall clock per finished arm times the arms still to come.
        None is a real answer - the view prints "estimating" rather than a guess.
        """
        if self.done <= 0 or self.total <= 0 or self.finished:
            return None
        per = self.elapsed() / self.done
        return max(0.0, per * max(0, self.total - self.done))

    # -- mutation ------------------------------------------------------------
    def observe(self, name: str = "", status: str = "running", found: int = 0) -> None:
        """Record one arm's state. Counters are NOT touched here.

        The counters come from one place only - the engine's own Stats through
        sync(), or advance() on a run that has no engine behind it. Letting both
        observe() and sync() move the same counter double-counted every arm.
        """
        if not name:
            return
        self.last_change = time.monotonic()
        self.current = name
        for i, w in enumerate(self.workers):
            if w.name == name:
                w.status = status
                if found:
                    w.found = found
                if i != len(self.workers) - 1:
                    self.workers.append(self.workers.pop(i))
                break
        else:
            self.workers.append(Worker(name=name, status=status, found=found))
        del self.workers[:-KEEP]

    def advance(self, found: int = 0) -> None:
        """One arm finished and no engine is counting for us."""
        self.done += 1
        self.last_change = time.monotonic()
        if found:
            self.findings += found

    def sync(self, stats) -> None:
        """Take a snapshot from the engine's own Stats object, when it is available.

        The engine already counts what it has done; reading its counters is how the
        view stays truthful without the engine knowing a view exists.
        """
        if stats is None:
            return
        before = (self.done, self.total, self.findings)
        self.done = int(getattr(stats, "done", self.done) or self.done)
        self.total = int(getattr(stats, "total", self.total) or self.total)
        self.findings = int(getattr(stats, "findings", self.findings) or self.findings)
        self.requests = int(getattr(stats, "requests", self.requests) or self.requests)
        if (self.done, self.total, self.findings) != before:
            self.last_change = time.monotonic()
        stage = getattr(stats, "stage", "")
        if stage:
            self.stage = stage
