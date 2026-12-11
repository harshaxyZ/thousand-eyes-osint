"""Worker plumbing: the context a worker gets, and a bounded way to run arms.

The workers are the four domains the brief names (personal/biodata, social,
job-and-education, networks) plus accounts, exposure and web. A worker does not
fetch by itself; it declares which registered arms answer its question, and this
module runs them in parallel under one deadline so the laptop survives.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Callable

from ..http import Client
from ..identity.graph import LeadGraph
from ..identity.ledger import ProofLedger
from ..registry import MODULES


@dataclass
class WorkerContext:
    client: Client
    ledger: ProofLedger
    graph: LeadGraph
    deadline: float
    emit: Callable = None
    results: dict = field(default_factory=dict)
    # handles whose account was tied to the email itself: their published profile
    # fields inherit that attribution (see workers/profiles.py)
    email_keyed_handles: set = field(default_factory=set)
    # handles whose published profile this run has already read, lowercased
    profiles_done: set = field(default_factory=set)
    # adult platforms are not reported unless the run asks for them (see workers/taxonomy)
    include_adult: bool = False
    # sha256 -> {kind, url, for}: the images this run can key an account to (verify.keyed_avatars)
    keyed_avatars: dict = field(default_factory=dict)

    def remaining(self) -> float:
        return max(0.0, self.deadline - time.time())

    def say(self, stage: str, note: str = "") -> None:
        if self.emit:
            try:
                self.emit(stage, note)
            except Exception:
                pass


def specs_for(names, seed_type: str):
    """The registry specs among `names` that accept this seed type."""
    out = []
    for spec in MODULES:
        if spec.name in names and seed_type in spec.seeds:
            out.append(spec)
    return out


def _timeout_for(spec, remaining: float, n: int) -> float:
    """Per-arm grant.

    A weight-5 arm (user-scanner, the 3029-host sweeps) is the arm that actually finds
    accounts: measured on a real address, user-scanner needs ~25s and was being killed at
    7s because the grant divided the budget by the arm count. Heavy arms get a floor of
    30s whenever the run can afford it; light arms stay short so they cannot squat.
    """
    if spec.weight >= 5:
        floor = 30.0
    elif spec.weight == 3:
        floor = 20.0
    else:
        floor = 8.0
    base = {1: 12.0, 2: 18.0, 3: 25.0}.get(spec.weight, 40.0)
    share = remaining / max(1, n)
    want = max(base, share, floor)
    return max(6.0, min(want, remaining - 2.0))


async def run_specs(ctx: WorkerContext, specs, seed: str, grant: float = 0.0,
                    sequential: bool = False, deadline: float = 0.0,
                    client=None, grace: float = 0.0) -> dict:
    """Run arms in parallel under the deadline. Returns name -> ModuleResult.

    One arm failing is a gap, never an exception that takes the run down: a worker
    that cannot answer says so and the dossier simply lacks that line.
    """
    from ..models import ModuleResult, publish_grant, _GRANT

    async def one(spec):
        # `deadline` is an absolute wall-clock bound for THIS set of arms. A sweep launched
        # in the background while the hop loop keeps running cannot read ctx.remaining():
        # the hop loop shortens ctx.deadline for its own light arms, and a sweep that read
        # it was killed at 19s of a 47s grant (measured).
        left = (deadline - time.time()) if deadline else ctx.remaining()
        if left <= 3.0:
            ctx.results[spec.name] = ModuleResult(
                skipped=spec.name + ": budget spent before this arm ran - re-run with a larger budget")
            return
        g = min(grant, left) if grant else _timeout_for(spec, left, len(specs))
        token = publish_grant(time.time() + g)
        try:
            res = await asyncio.wait_for(spec.fn(client if client is not None else ctx.client,
                                                seed), timeout=g + grace)
        except asyncio.TimeoutError:
            res = ModuleResult(error=spec.name + ": timed out after " + str(int(g)) +
                               "s (budget-limited: re-run with a larger budget)")
        except Exception as exc:
            res = ModuleResult(error=spec.name + ": " + type(exc).__name__ + " - " + str(exc)[:120])
        finally:
            try:
                _GRANT.reset(token)
            except Exception:
                pass
        ctx.results[spec.name] = res
        ctx.say(spec.name, ("ok" if res.ok() else (res.error or res.skipped or "?"))[:90])
        return res

    if sequential:
        # Heavy sweeps spawn their own processes and are measured wall-clock bound; two
        # at once on one laptop is how the machine crawls and how the sites start 403ing.
        for spec in specs:
            await one(spec)
    else:
        await asyncio.gather(*[one(s) for s in specs])
    return dict(ctx.results)
