"""The scheduler: one queue of (node, arm) jobs, ordered by what has actually paid off.

This replaces the wave logic. There are no stages to wait for: a worker finishes a job, the
job may add new nodes, and the new nodes become new jobs that go into the same queue. That
is the wildfire - the queue is the search plan and it grows as the graph grows.

Ordering is the part that makes three thousand platforms fit a budget. Every arm carries a
score measured from our own runs: how often it confirmed something, per second it costs.
A job's priority is the arm's measured yield for this kind of node, so the next request
goes where requests have historically paid. An arm that has never confirmed anything sinks
to the back on its own, without anyone hard-coding a list of good sites.

Two behaviours are deliberate:
  * A job that raises becomes a gap with its cause, never an exception that takes the run
    down. One arm failing is information; the run continues.
  * Jobs added while the run is in flight are picked up on the next tick. The queue is
    never "closed", because a confirmed node is exactly the thing that adds work.
"""

from __future__ import annotations

import asyncio
import heapq
import time
from dataclasses import dataclass, field


@dataclass
class Job:
    node: str                 # node label, e.g. "handle:harshaxyz"
    arm: str                  # the arm that will run
    run: object               # async callable taking no arguments
    score: float = 0.5        # measured yield; higher runs first
    domain: str = ""          # personal | social | work | biodata
    meta: dict = field(default_factory=dict)


class Scheduler:
    def __init__(self, budget, max_workers: int = 8, floor: float = 1.0,
                 on_progress=None):
        self.budget = budget
        self.max_workers = max_workers
        self.floor = floor            # seconds that must be left before a new job starts
        self.on_progress = on_progress or (lambda *a, **k: None)
        self._heap: list = []
        self._seq = 0
        self.gaps: list = []
        self.ran: dict = {}           # arm -> {"runs": n, "hits": n, "seconds": s}
        self.done = 0
        self.queued_total = 0

    # -- queue ---------------------------------------------------------------
    def add(self, job: Job) -> None:
        self._seq += 1
        heapq.heappush(self._heap, (-float(job.score), self._seq, job))
        self.queued_total += 1

    def add_many(self, jobs) -> None:
        for j in jobs:
            self.add(j)

    def pending(self) -> int:
        return len(self._heap)

    def _pop(self):
        while self._heap:
            _score, _seq, job = heapq.heappop(self._heap)
            return job
        return None

    # -- yield ---------------------------------------------------------------
    def yield_of(self, arm: str) -> float:
        """Measured confirmations per second for an arm, with a prior for unseen arms."""
        st = self.ran.get(arm)
        if not st or st["seconds"] <= 0:
            return 0.5
        if not st["hits"]:
            return 0.02
        # Confirmations per second, capped: an arm that answers in 20ms would otherwise
        # dominate the queue on speed alone and starve the arms that find people.
        return min(5.0, st["hits"] / st["seconds"])

    def _record(self, job: Job, seconds: float, hits: int, error: str = "") -> None:
        st = self.ran.setdefault(job.arm, {"runs": 0, "hits": 0, "seconds": 0.0})
        st["runs"] += 1
        st["hits"] += hits
        st["seconds"] += seconds
        if error:
            self.gaps.append(job.arm + ": " + error)

    # -- running -------------------------------------------------------------
    async def _one(self, job: Job) -> int:
        t0 = time.time()
        try:
            out = await job.run()
            hits = int(out or 0)
            self._record(job, time.time() - t0, hits)
            return hits
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self._record(job, time.time() - t0, 0,
                         type(exc).__name__ + " - " + str(exc)[:120])
            return 0

    async def run(self) -> dict:
        """Run until the queue is empty or the budget is spent. Returns a summary."""
        t0 = time.time()
        pending: set = set()
        while True:
            while (len(pending) < self.max_workers and self.pending()
                   and not self.budget.expired(self.floor)):
                job = self._pop()
                if job is None:
                    break
                self.on_progress(job.arm, "start", job.node)
                pending.add(asyncio.create_task(self._one(job)))
            if not pending:
                break
            done, pending = await asyncio.wait(
                pending, timeout=0.5, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                try:
                    t.result()
                except Exception:
                    pass
                self.done += 1
            if self.budget.expired(0.0) and not pending:
                break
        for t in pending:
            t.cancel()
        return {"done": self.done, "queued": self.queued_total,
                "left": self.pending(), "gaps": list(self.gaps),
                "seconds": round(time.time() - t0, 1),
                "eta": round(self.budget.eta(self.done, max(1, self.queued_total)), 1),
                "arms": {k: {"runs": v["runs"], "hits": v["hits"],
                             "seconds": round(v["seconds"], 1)}
                         for k, v in self.ran.items()}}
