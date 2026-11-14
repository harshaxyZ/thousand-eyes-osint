"""The engine: seed in, evidence out.

GHOST TWIN: a synthetic identity walks the same module set; anything it also
finds is subtracted. CASCADE: confirmed facts become new seeds (bounded by
depth + budget).
"""

from __future__ import annotations

import asyncio
import random
import string
import time
from dataclasses import dataclass, field

from .http import Client, describe
from .ledger import Ledger
from .models import Finding, ModuleResult, Node
from .progress import Stats, Tracker
from .registry import MODULES, ModuleSpec

RUN_ID = time.strftime("%Y%m%d-%H%M%S")


def ghost_email() -> str:
    r = "".join(random.choices(string.ascii_lowercase + string.digits, k=12))
    return "ghost-" + r + "@ghost-" + r + ".invalid"


def ghost_handle() -> str:
    return "gh-" + "".join(random.choices(string.ascii_lowercase + string.digits, k=14))


@dataclass
class ScanResult:
    seed: str
    seed_type: str
    findings: list = field(default_factory=list)
    failures: list = field(default_factory=list)
    skipped: list = field(default_factory=list)
    checked: dict = field(default_factory=dict)
    nodes: list = field(default_factory=list)
    stats: dict = field(default_factory=dict)
    ghost: dict = field(default_factory=dict)
    started: float = field(default_factory=time.time)

    def by_kind(self) -> dict:
        out = {}
        for f in self.findings:
            out.setdefault(f.kind, []).append(f)
        return out


class Engine:
    def __init__(self, budget: float = 180.0, depth: int = 2, quiet: bool = False,
                 tor: str = "", url_log: str = "", cache_ttl: int = 86400,
                 only=None, ghost: bool = True):
        self.budget = budget
        self.depth = depth
        self.quiet = quiet
        self.tor = tor
        self.url_log = url_log
        self.cache_ttl = cache_ttl
        self.only = only
        self.ghost = ghost

    def specs_for(self, seed_type: str):
        specs = [m for m in MODULES if seed_type in m.seeds]
        if self.only:
            keep = {o.lower() for o in self.only}
            specs = [s for s in specs if s.name.lower() in keep]
        return specs

    async def _run_one(self, client: Client, spec: ModuleSpec, seed: str, timeout: float):
        t0 = time.time()
        try:
            res = await asyncio.wait_for(spec.fn(client, seed), timeout=timeout)
            if not isinstance(res, ModuleResult):
                res = ModuleResult(error=spec.name + ": module returned " + type(res).__name__)
        except asyncio.TimeoutError:
            res = ModuleResult(error=spec.name + ": timed out after " + format(timeout, ".0f") + "s")
        except Exception as exc:
            res = ModuleResult(error=spec.name + ": " + describe(exc))
        return res, time.time() - t0

    async def run(self, seed: str, seed_type: str = "email") -> ScanResult:
        result = ScanResult(seed=seed, seed_type=seed_type)
        specs = self.specs_for(seed_type)
        if not specs:
            result.failures.append(("registry", "no modules answer seed type " + seed_type))
            return result

        decoy = ghost_email() if seed_type == "email" else ghost_handle()
        ghost_specs = specs if self.ghost else []
        stats = Stats(total_modules=len(specs) + len(ghost_specs))
        deadline = time.time() + self.budget
        ghost_keys: set = set()
        ghost_count = 0

        ledger = Ledger()
        async with Client(timeout=12.0, url_log=self.url_log, tor=self.tor) as client:
            with Tracker(stats, quiet=self.quiet) as tracker:
                tasks = []

                async def _tagged(spec, target_seed, is_ghost, timeout):
                    res, elapsed = await self._run_one(client, spec, target_seed, timeout)
                    return spec, is_ghost, res, elapsed

                for spec in specs:
                    per = max(4.0, min(30.0, self.budget / max(len(specs), 1) * 2))
                    tasks.append(asyncio.create_task(_tagged(spec, seed, False, per)))
                for spec in ghost_specs:
                    tasks.append(asyncio.create_task(_tagged(spec, decoy, True, 15.0)))

                for fut in asyncio.as_completed(tasks):
                    spec, is_ghost, res, elapsed = await fut
                    if is_ghost:
                        ghost_count += len(res.findings)
                        for f in res.findings:
                            ghost_keys.add((f.title or "").strip().lower())
                            ghost_keys.add((f.url or "").strip().lower())
                        stats.module_done(spec.name + "~ghost", elapsed, 0, "ghost")
                        tracker.update("ghost control · " + spec.name)
                        continue
                    if res.skipped:
                        result.skipped.append((spec.name, res.skipped))
                        stats.module_done(spec.name, elapsed, 0, "skipped")
                    elif res.error:
                        result.failures.append((spec.name, res.error))
                        stats.module_done(spec.name, elapsed, 0, "error")
                    else:
                        for f in res.findings:
                            f.seed = seed
                        result.findings.extend(res.findings)
                        stats.module_done(spec.name, elapsed, len(res.findings), "ok")
                    result.checked[spec.name] = res.checked
                    tracker.update(spec.name + " · " + str(len(res.findings)) + " found")
                    if time.time() > deadline and not is_ghost:
                        break

        ledger.add(result.findings, RUN_ID)
        ledger.close()

        result.ghost = {"decoy": decoy, "findings": ghost_count, "modules": len(ghost_specs)}
        result.findings = self._dedupe(self._filter_ghost(result.findings, ghost_keys, seed))
        sites_found = sum(1 for f in result.findings if f.kind == "account")
        result.stats = {
            "elapsed": round(stats.elapsed(), 1),
            "modules": len(specs),
            "ok": stats.ok, "failed": stats.failed, "skipped": stats.skipped,
            "findings": len(result.findings),
            "requests": client.n_requests, "cached": client.n_cached,
            "sites_checked": sum(result.checked.values()) or sites_found,
            "sites_found": sites_found,
        }
        return result

    def _filter_ghost(self, findings, ghost_keys: set, seed: str):
        out = []
        local = seed.split("@")[0].lower()
        for f in findings:
            if (f.title or "").strip().lower() in ghost_keys:
                continue
            if (f.url or "").strip().lower() in ghost_keys:
                continue
            if local and local in (f.url or "").lower() and f.kind == "account" and not f.snippet:
                continue
            out.append(f)
        return out

    @staticmethod
    def _dedupe(findings):
        seen = {}
        for f in findings:
            k = f.key()
            if k not in seen or f.confidence > seen[k].confidence:
                seen[k] = f
        return sorted(seen.values(), key=lambda f: (f.tier, -f.confidence))
