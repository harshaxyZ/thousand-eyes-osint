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

The clock is the scheduler's job, not the caller's. A job's slice is worked out when the
job is dequeued - what is actually left of the run, not what was left when it was queued -
and the job is cut at that slice. Without this a single late-starting arm could carry the
run past its budget: measured, a 45s slice computed at enqueue let a job start at second
70 of a 90s run and finish at 115. A cut job is not a gap and not a miss: the arm never
answered, so charging it with a zero would sink its measured yield for the rest of the run.

Fairness is per node. One node may hold at most `max_per_node` workers, so a node with
twenty arms cannot starve the rest of the graph, and while several nodes have work the
slice is shared between them instead of handed to whoever got there first. An arm that
declares its own slice (a sweep, the registration check) keeps it: those are the arms whose
need is known, and a fair share of a crowded queue would cut them in half.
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
    slice: float = 0.0        # seconds this arm needs; 0.0 = take the scheduler's default
    meta: dict = field(default_factory=dict)


class Scheduler:
    def __init__(self, budget, max_workers: int = 8, floor: float = 1.0,
                 slice_seconds: float = 15.0, min_slice: float = 5.0,
                 max_per_node: int = 3, cancel_grace: float = 5.0, on_progress=None):
        self.budget = budget
        self.max_workers = max_workers
        self.floor = floor            # seconds that must be left before a new job starts
        self.slice_seconds = slice_seconds   # default ceiling for one job
        self.min_slice = min_slice           # the shortest slice worth starting
        self.max_per_node = max(1, int(max_per_node))
        self.cancel_grace = float(cancel_grace)   # how long a cancelled job gets to clean up
        self.on_progress = on_progress or (lambda *a, **k: None)
        self._heap: list = []
        self._seq = 0
        self.gaps: list = []
        self.ran: dict = {}           # arm -> {"runs": n, "hits": n, "seconds": s}
        self.node_seconds: dict = {}  # node -> seconds spent, so fairness can be seen
        self.lanes: dict = {}         # domain -> {queued, done, seconds, hits, cut}
        self.cut = 0                  # jobs stopped at their slice
        self.done = 0
        self.queued_total = 0

    # -- queue ---------------------------------------------------------------
    def add(self, job: Job) -> None:
        self._seq += 1
        heapq.heappush(self._heap, (-float(job.score), self._seq, job))
        self.queued_total += 1
        lane = self.lanes.setdefault(self._lane_of(job),
                                     {"queued": 0, "done": 0, "seconds": 0.0,
                                      "hits": 0, "cut": 0})
        lane["queued"] += 1

    @staticmethod
    def _lane_of(job: Job) -> str:
        return job.domain or "personal"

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

    def _next_job(self, running: dict):
        """The best job whose node is not already holding more than its share of workers."""
        held = []
        chosen = None
        while self._heap:
            _score, _seq, cand = heapq.heappop(self._heap)
            if running.get(cand.node, 0) < self.max_per_node:
                chosen = cand
                break
            held.append((_score, _seq, cand))
        for item in held:
            heapq.heappush(self._heap, item)
        return chosen

    @staticmethod
    def _running_by_node(pending: dict) -> dict:
        counts: dict = {}
        for job in pending.values():
            counts[job.node] = counts.get(job.node, 0) + 1
        return counts

    def _active_nodes(self, pending: dict) -> set:
        labels = {job.node for job in pending.values()}
        for _score, _seq, job in self._heap:
            labels.add(job.node)
        return labels

    # -- the clock -----------------------------------------------------------
    def slice_for(self, job: Job, active_nodes=()) -> float:
        """How long this job may run, worked out now rather than when it was queued."""
        left = self.budget.available()
        if left <= 0:
            return 0.0
        want = float(job.slice or self.slice_seconds)
        nodes = len(set(active_nodes))
        if nodes > 1 and not job.slice:
            # Several nodes have work: no single job gets the rest of the clock.
            want = max(self.min_slice, min(want, left / nodes))
        return max(0.0, min(want, left))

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
        self.node_seconds[job.node] = self.node_seconds.get(job.node, 0.0) + seconds
        lane = self.lanes.setdefault(self._lane_of(job),
                                     {"queued": 0, "done": 0, "seconds": 0.0,
                                      "hits": 0, "cut": 0})
        lane["done"] += 1
        lane["seconds"] += seconds
        lane["hits"] += hits
        st = self.ran.setdefault(job.arm, {"runs": 0, "hits": 0, "seconds": 0.0})
        st["runs"] += 1
        st["hits"] += hits
        st["seconds"] += seconds
        if error:
            self.gaps.append(job.arm + ": " + error)

    # -- running -------------------------------------------------------------
    async def _timed(self, job: Job, seconds: float) -> int:
        """One job, with its slice as a hard stop."""
        t0 = time.time()
        try:
            out = await asyncio.wait_for(job.run(), timeout=seconds)
            hits = int(out or 0)
            self._record(job, time.time() - t0, hits)
            self.on_progress(job.arm, "done", job.node)
            return hits
        except asyncio.TimeoutError:
            # Stopped at its slice. Not a gap and not a miss: the arm never answered, so
            # recording a zero here would sink its yield for the rest of the run.
            self.cut += 1
            elapsed = time.time() - t0
            self.node_seconds[job.node] = self.node_seconds.get(job.node, 0.0) + elapsed
            lane = self.lanes.setdefault(self._lane_of(job),
                                         {"queued": 0, "done": 0, "seconds": 0.0,
                                          "hits": 0, "cut": 0})
            lane["done"] += 1
            lane["seconds"] += elapsed
            lane["cut"] += 1
            return 0
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            self._record(job, time.time() - t0, 0,
                         type(exc).__name__ + " - " + str(exc)[:120])
            return 0

    # -- lanes ---------------------------------------------------------------
    def lane_eta(self) -> float:
        """How long the work still queued needs, taking the slowest lane.

        The lanes run in parallel, so the run is not the sum of them and not their average
        either: it is the one with the most left to do at its own measured rate. That is
        the number a person waiting on this actually wants.
        """
        worst = 0.0
        for lane in self.lanes.values():
            left = lane["queued"] - lane["done"]
            if left <= 0 or lane["done"] <= 0:
                continue
            per = lane["seconds"] / lane["done"]
            worst = max(worst, per * left)
        return min(worst, max(0.0, self.budget.remaining()))

    def _put_back(self, job: Job) -> None:
        """Return a job to the queue without counting it as queued twice."""
        self._seq += 1
        heapq.heappush(self._heap, (-float(job.score), self._seq, job))

    async def run(self) -> dict:
        """Run until the queue is empty or the budget is spent. Returns a summary."""
        t0 = time.time()
        pending: dict = {}            # task -> job
        while True:
            while (len(pending) < self.max_workers and self.pending()
                   and not self.budget.expired(self.floor)):
                job = self._next_job(self._running_by_node(pending))
                if job is None:
                    break
                seconds = self.slice_for(job, self._active_nodes(pending))
                if seconds <= 0:
                    self._put_back(job)
                    break
                self.on_progress(job.arm, "start", job.node)
                pending[asyncio.create_task(self._timed(job, seconds))] = job
            if not pending:
                break
            done, _still = await asyncio.wait(
                list(pending), timeout=0.5, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                pending.pop(t, None)
                try:
                    t.result()
                except Exception:
                    pass
                self.done += 1
            if self.budget.expired(0.0) and not pending:
                break
        if pending:
            for t in list(pending):
                t.cancel()
            # Wait for the cancellations here, where the time they take is visible, rather
            # than letting them run on after the dossier is printed: a cancelled sweep
            # holding a subprocess and a connection pool took 28 seconds to unwind, and all
            # of it landed after the person had already been shown their results.
            try:
                await asyncio.wait(list(pending), timeout=self.cancel_grace)
            except Exception:
                pass
        return {"done": self.done, "queued": self.queued_total,
                "left": self.pending(), "gaps": list(self.gaps),
                "cut": self.cut,
                "seconds": round(time.time() - t0, 1),
                "eta": round(self.lane_eta(), 1),
                "lanes": {k: {"queued": v["queued"], "done": v["done"],
                              "seconds": round(v["seconds"], 1), "hits": v["hits"],
                              "cut": v["cut"]}
                          for k, v in self.lanes.items()},
                "nodes": {k: round(v, 1) for k, v in self.node_seconds.items()},
                "arms": {k: {"runs": v["runs"], "hits": v["hits"],
                             "seconds": round(v["seconds"], 1)}
                         for k, v in self.ran.items()}}
