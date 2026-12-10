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
from .models import Finding, ModuleResult, publish_grant, _GRANT, Node
from .progress import Stats, Tracker
from .registry import MODULES, ModuleSpec

RUN_ID = time.strftime("%Y%m%d-%H%M%S")


# A bare "status 403" reads like a fact about the subject. It is a fact about the
# network: the site refused us. One place annotates every module's bare status code so
# a block can never be skimmed as "no account" (measured on this box: namemc, chess.com
# and codeberg all answer 403 to curl with the same UA, so it is the edge, not the code).
_BARE_STATUS = __import__("re").compile(r"status (401|403|429|451|5\d\d)\s*$")
_STATUS_MEANING = {
    "401": "the API wants credentials - a gap, not a negative",
    "403": "the site blocked this network (edge/WAF) - a gap, not a negative",
    "429": "rate limited from this network - a gap, not a negative",
    "451": "unavailable for legal reasons - a gap, not a negative",
}


def _explain_status(msg: str) -> str:
    m = _BARE_STATUS.search(msg or "")
    if not m:
        return msg
    code = m.group(1)
    return msg + " - " + _STATUS_MEANING.get(
        code, "the site failed server-side (5xx) - a gap, not a negative")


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





def lattice(name: str) -> list:
    """Handle candidates derived from a confirmed display name.

    subject42 / subject43 both came from one human called asha; this is
    how a name becomes the set of handles worth testing. Nothing here is ever
    reported - the candidates must be confirmed by a site's own hit rule.
    """
    import re as _re
    parts = [p for p in _re.split(r"[^A-Za-z0-9]+", name.lower()) if p.isalnum() and p]
    if not parts:
        return []
    joined = "".join(parts)
    if len(joined) < 5 or len(joined) > 20:
        return []
    cands = [joined]
    if len(parts) >= 2:
        cands.append(parts[0] + parts[-1])          # asha + patel
        cands.append(parts[0][0] + parts[-1])       # hpatel
        cands.append(parts[0] + "_" + parts[-1])
        cands.append(parts[0] + "." + parts[-1])
    cands.append(parts[0] + "_")
    seen, out = set(), []
    for c in cands:
        if 4 <= len(c) <= 24 and c not in seen and c.isascii():
            seen.add(c)
            out.append(c)
    return out[:3]


PUBLIC_MAIL = {"gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com",
               "yahoo.com", "icloud.com", "me.com", "proton.me", "protonmail.com",
               "aol.com", "gmx.com", "yandex.com", "mail.ru", "zoho.com", "qq.com"}


def derive_next(seed: str, seed_type: str, findings) -> list:
    """Every confirmed fact is a new seed. This is the wildfire.

    Returns (value, type, speculative). ``speculative`` is True ONLY for handle
    candidates produced by the name variant lattice: those are guesses, and an
    account found on one may belong to a different person who shares the guess.
    The email local part and the domain are NOT speculative - they are the
    subject's own identifiers, not mutations of a name.
    """
    out = []
    known = set()
    if seed_type == "email":
        local = seed.split("@")[0].lower()
        if len(local) >= 3 and local not in ("admin", "info", "mail", "contact", "support"):
            out.append((local, "handle", False))
            known.add(local)
        domain = seed.split("@")[-1].lower()
        if domain not in PUBLIC_MAIL:
            out.append((domain, "domain", False))
    for f in findings:
        cls = (f.data or {}).get("class")
        if cls == "image" and (f.url or "").startswith("http"):
            out.append((f.url, "image", False))
        val = str((f.data or {}).get("value") or "").strip()
        if cls == "name" and 2 <= len(val) <= 60 and val.lower() not in known:
            # The name ITSELF is a lead: the records arm (Wikidata, OpenAlex,
            # CourtListener, OpenSanctions) only answers name seeds. Without this
            # the email -> name -> public-records chain silently never ran.
            out.append((val, "name", f.confidence < 0.6))
            # VARIANT LATTICE: a human's handle is a mutation of their name.
            # Only ASCII, only >=5 chars, capped - and every candidate still has
            # to be confirmed by a site's own hit rule before it becomes a finding.
            for cand in lattice(val):
                if cand not in known:
                    out.append((cand, "handle", True))
                    known.add(cand)
            known.add(val.lower())
        elif cls == "employer" and val and val.lower() not in known:
            out.append((val.strip(), "name", f.confidence < 0.6))
            known.add(val.lower())
    # dedupe, keep order, cap the frontier growth
    seen, final = set(), []
    for v, t, spec in out:
        k = (v.lower(), t)
        if k in seen:
            continue
        seen.add(k)
        final.append((v, t, spec))
    return final[:4]


# A speculative lattice handle (a name-mutation guess) may still surface real
# candidate accounts, but it must not eat the subject's own sweep budget.
# It gets this fraction of the remaining grant, cheapest sweep first.
_SPEC_HEAVY_FRACTION = 0.25


def module_timeout(weight: int, budget: float, nspecs: int, remaining: float) -> float:
    """Per-module timeout, clamped to the remaining wall clock.

    The old formula was max(floor, min(ceil, budget/nspecs*2)) with a 240s floor for heavy
    modules - so a --quick run with a 45s budget STILL gave every heavy module a 240s leash
    and overran to 57s (measured). Clamping to `remaining` makes the budget authoritative:
    a module only earns a long leash when there is real time left to spend it on.
    """
    if weight >= 5:
        floor, cap = 240.0, 300.0
    elif weight > 1:
        floor, cap = 75.0, 120.0
    else:
        floor, cap = 6.0, 30.0
    share = max(floor, min(cap, budget / max(nspecs, 1) * 2))
    return max(1.0, min(share, remaining))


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
        token = publish_grant(t0 + max(1.0, timeout - 3.0))
        try:
            res = await asyncio.wait_for(spec.fn(client, seed), timeout=timeout)
            if not isinstance(res, ModuleResult):
                res = ModuleResult(error=spec.name + ": module returned " + type(res).__name__)
        except asyncio.TimeoutError:
            # A timeout caused by the BUDGET is not the module failing: say which it was,
            # so the reader knows to re-run with a bigger budget instead of assuming the
            # source is broken.
            _why = ""
            if timeout < 45.0:
                _why = " (budget-limited: this arm wants more wall clock - re-run with --budget 180 or --deep)"
            res = ModuleResult(error=spec.name + ": timed out after " + format(timeout, ".0f") + "s" + _why)
        except Exception as exc:
            res = ModuleResult(error=spec.name + ": " + describe(exc))
        finally:
            _GRANT.reset(token)
        if res.error:
            res.error = _explain_status(res.error)
        return res, time.time() - t0

    async def run(self, seed: str, seed_type: str = "email") -> ScanResult:
        result = ScanResult(seed=seed, seed_type=seed_type)
        decoy = ghost_email() if seed_type == "email" else ghost_handle()
        deadline = time.time() + self.budget
        ghost_keys, ghost_count = set(), 0
        ghost_done = False
        max_leads = int(__import__('os').environ.get('TE_MAX_LEADS', '6'))
        frontier = [(seed, seed_type, 0, False)]
        seen = {(seed.strip().lower(), seed_type)}
        stats = Stats(0)
        ledger = Ledger()

        async with Client(timeout=12.0, url_log=self.url_log, tor=self.tor) as client:
            tracker = Tracker(stats, quiet=self.quiet)
            tracker.__enter__()
            try:
                while frontier and time.time() < deadline:
                    cur_seed, cur_type, depth, cur_spec = frontier.pop(0)
                    specs = self.specs_for(cur_type)
                    if not specs:
                        continue
                    stats.total += len(specs)
                    if depth == 0:
                        stats.stage = "seed"
                    tracker.update("lead " + cur_seed + " (" + cur_type + ", depth " + str(depth) + ")")

                    tasks = []

                    async def _tagged(spec, target_seed, is_ghost, timeout):
                        res, elapsed = await self._run_one(client, spec, target_seed, timeout)
                        return spec, is_ghost, res, elapsed

                    remaining = max(1.0, deadline - time.time())
                    heavy = [s for s in specs if s.weight >= 5]
                    light = [s for s in specs if s.weight < 5]
                    heavy_results = []

                    # HEAVY full-dataset sweeps run SEQUENTIALLY. Measured, three
                    # concurrent sweeps aggregate to ~10.7 probes/s vs 19/s standalone
                    # (one process's HTTP pool + GIL), and the tail ones are then starved
                    # by min(share, remaining) - v16 lost maigret to that at 600s. Serial,
                    # each with a full grant, covers the whole dataset in ~185s; the light
                    # arms then run concurrently on whatever wall clock is left.
                    #
                    # They run for the subject's own identifier AND for speculative
                    # handle leads - but a speculative lead (a name-mutation guess)
                    # gets only a FRACTION of the grant, cheapest-first (wmn ->
                    # sherlock -> maigret), so the guess can surface candidates
                    # without eating the subject's sweep. Those candidates are
                    # downgraded to handle_only (0.35) by the attribution block
                    # below, so they can never read as the subject's accounts.
                    run_heavy = bool(heavy) and depth <= 2
                    if run_heavy:
                        for spec in heavy:
                            remaining = max(1.0, deadline - time.time())
                            if remaining <= 10.0:
                                break
                            # hold back enough for the concurrent light arms afterwards
                            # The 45s holdback reserves wall clock for the light arms that
                            # run afterwards. On a --quick (45s) budget that holdback is the
                            # whole run, which starved user-scanner - the highest-recall arm -
                            # to a 20s timeout on a live run. Hold back a proportion instead.
                            _hold = min(45.0, max(8.0, remaining * 0.25))
                            if cur_spec:
                                # a name-mutation guess: a fraction of the grant, and
                                # depth 2 is a fraction of a fraction
                                frac = _SPEC_HEAVY_FRACTION * (0.5 if depth >= 2 else 1.0)
                                grant = max(15.0, min(300.0, (remaining - _hold) * frac))
                            else:
                                grant = max(20.0, min(300.0, remaining - _hold))
                            if grant < 60.0:
                                result.skipped.append((
                                    spec.name,
                                    "given " + format(grant, ".0f") + "s by this budget - this arm is a "
                                    "full-dataset sweep and needs --budget 180+ to finish"))
                            _hres, _hel = await self._run_one(client, spec, cur_seed, grant)
                            heavy_results.append((spec, _hres, _hel))
                            tracker.update(spec.name + " · " + str(len(_hres.findings)) + " found (heavy)")

                    remaining = max(1.0, deadline - time.time())
                    for spec in light:
                        per = module_timeout(spec.weight, self.budget, len(specs), remaining)
                        tasks.append(asyncio.create_task(_tagged(spec, cur_seed, False, per)))
                    if self.ghost and not ghost_done and cur_type == seed_type:
                        # Heavy tools (weight>=5) spawn their own processes; running a second
                        # instance as the decoy corrupts both. They are excluded from the
                        # ghost pass and rely on the URL/token filters instead.
                        ghost_specs = [x for x in specs if x.weight < 5]
                        stats.total += len(ghost_specs)
                        for spec in ghost_specs:
                            tasks.append(asyncio.create_task(_tagged(spec, decoy, True, 15.0)))
                        ghost_done = True

                    arm_findings = []

                    def _ingest(spec, res, elapsed, is_ghost):
                        """One module's result into the arm: ghost calibration, skip/error,
                        or verified findings. Shared by the sequential heavy sweeps and the
                        concurrent light arms so both paths count identically."""
                        nonlocal ghost_count
                        if is_ghost:
                            ghost_count += len(res.findings)
                            for f in res.findings:
                                # A ghost TITLE key is fabrication evidence only for POSITIVE
                                # EXISTENCE claims. An identity that cannot exist cannot have real
                                # accounts / records / breaches / keys - a module reporting one for
                                # the decoy IS fabricating (e.g. gosearch returns "Pwned: 10000
                                # passwords" for ANY input). So those kinds are keyed by title.
                                # Absence-style SIGNAL findings are the OPPOSITE: a decoy domain
                                # legitimately LACKS SPF/DMARC, so keying on signal titles deleted a
                                # REAL domain's true 'SPF missing' warning (defect #24). Hence:
                                # title keys only from existence kinds; URL keys only when decoy-
                                # specific (a shared constant endpoint is not fabrication - #10).
                                if f.kind in ("account", "identity", "record", "breach", "key"):
                                    ghost_keys.add((f.title or "").strip().lower())
                                _gu = (f.url or "").strip().lower()
                                if _gu and decoy.lower() in _gu:
                                    ghost_keys.add(_gu)
                            stats.module_done(spec.name + "~ghost", elapsed, 0, "ghost")
                            return
                        if res.skipped:
                            result.skipped.append((spec.name, res.skipped))
                            stats.module_done(spec.name, elapsed, 0, "skipped")
                        elif res.error:
                            result.failures.append((spec.name, res.error))
                            stats.module_done(spec.name, elapsed, 0, "error")
                        else:
                            for f in res.findings:
                                f.seed = cur_seed
                            arm_findings.extend(res.findings)
                            stats.module_done(spec.name, elapsed, len(res.findings), "ok")
                        result.checked[spec.name] = res.checked
                        tracker.update(spec.name + " · " + str(len(res.findings)) + " found")

                    # heavy sweeps were produced sequentially above - ingest them first so
                    # their findings are present before the cascade derives new leads
                    for _hs, _hr, _hel in heavy_results:
                        _ingest(_hs, _hr, _hel, False)
                    for fut in asyncio.as_completed(tasks):
                        spec, is_ghost, res, elapsed = await fut
                        _ingest(spec, res, elapsed, is_ghost)

                    # A fact learned from a DERIVED lead is not a fact about the seed.
                    # The cascade derives handles from a name ("torvalds" -> "linus"),
                    # and another platform may have a different person holding that
                    # handle. Their display name (e.g. "Hemant") is then a stranger's
                    # name, not the subject's. Downgrade identity evidence on any
                    # lead below the seed so it can never read as confirmed.
                    if depth > 0 or cur_spec:
                        from .models import EVIDENCE_WEIGHT as _W
                        for f in arm_findings:
                            _cls = (f.data or {}).get("class")
                            # name/geo from any non-seed lead, OR any finding at all from a
                            # SPECULATIVE lattice handle (a name mutation, not the subject's own
                            # identifier), is handle-reuse evidence until corroborated. An account
                            # found on "ashan" may belong to a different person entirely.
                            if _cls in ("name", "geo") and f.evidence == "body_named":
                                _down = True
                            elif cur_spec:
                                _down = True
                            else:
                                _down = False
                            if _down and f.confidence > _W["handle_only"]:
                                f.evidence = "handle_only"
                                f.confidence = min(f.confidence, _W["handle_only"])
                                f.tier = max(f.tier, 3)
                                f.data["attribution"] = ("speculative-handle: name-variant guess, "
                                                         "may be a different person")
                                f.data["derived_from"] = cur_seed
                    result.findings.extend(arm_findings)
                    if depth < self.depth and time.time() < deadline and len(seen) < max_leads:
                        for nxt, ntype, nspec in derive_next(cur_seed, cur_type, arm_findings):
                            key = (nxt.strip().lower(), ntype)
                            if key in seen or key[1] == seed_type and key[0] == seed.lower():
                                continue
                            seen.add(key)
                            frontier.append((nxt, ntype, depth + 1, bool(nspec)))
                            tracker.update("new lead: " + nxt + " (" + ntype + ")")
            finally:
                tracker.__exit__()

        from .snapshots import diff as _snapshot_diff
        try:
            # Build coverage set: which (source, identifier) pairs were actually
            # re-probed this run. The snapshot diff uses this to gate VANISHED
            # claims - an absence is only real if we looked and did not find it.
            _covered = set()
            for f in result.findings:
                _covered.add((f.source or "?") + "|" + (f.seed or "").strip().lower())
            # Also mark every module that ran (even ones that found nothing)
            # so non-account findings (breaches, records) can be diffed too.
            for spec_name in result.checked:
                for lead_seed in seen:
                    _covered.add(spec_name + "|" + lead_seed[0].strip().lower())
            # The budget rides along with the module set: a run that probed a
            # fraction of the hosts cannot be diffed against a run that probed
            # them all, or every host it never reached reads as "VANISHED".
            timeline = _snapshot_diff(seed, result.findings,
                                      [x.name for x in self.specs_for(seed_type)],
                                      covered_sources=_covered,
                                      budget=self.budget)
            # A "timeline reset (module set changed)" entry is a METHOD note: it says the
            # diff was suppressed because two runs tested different modules. It is not a
            # claim about the subject, so it must NOT count as a finding - otherwise a
            # provably-fabricated identity reports "1 finding" (LEAD-2's zero-claim breaks).
            for t in timeline:
                if (t.data or {}).get("change") == "reset":
                    result.skipped.append(("scrub-map", t.snippet or "timeline diff suppressed (module set changed)"))
                else:
                    result.findings.append(t)
        except Exception:
            timeline = []
        ledger.add(result.findings, RUN_ID)
        ledger.close()

        result.ghost = {"decoy": decoy, "findings": ghost_count, "modules": (stats.total if ghost_done else 0)}
        result.findings = self._dedupe(self._filter_ghost(result.findings, ghost_keys, seed))

        # A HANDLE IS NOT A PERSON. Auditing the handle "torvalds" returns whatever
        # HuggingFace/Lichess users happen to hold that handle - one of them is Linus,
        # another is a stranger called Hemant. So a name or location found via a handle
        # seed is only confirmed when at least TWO independent sources agree on it;
        # otherwise it is handle-reuse evidence (0.35) and must not read as identity.
        if seed_type == "handle":
            from collections import defaultdict
            from .models import EVIDENCE_WEIGHT as _W
            agree = defaultdict(set)
            for f in result.findings:
                if (f.data or {}).get("class") in ("name", "geo", "employer", "url", "bio"):
                    val = str((f.data or {}).get("value") or "").strip().lower()
                    if val:
                        agree[val].add(f.source)
            for f in result.findings:
                if (f.data or {}).get("class") in ("name", "geo", "employer", "url", "bio"):
                    val = str((f.data or {}).get("value") or "").strip().lower()
                    sources = agree.get(val, set())
                    if len(sources) >= 2:
                        f.evidence = "body_named"
                        f.confidence = 1.0
                        f.data["corroborated_by"] = sorted(sources)
                    else:
                        f.evidence = "handle_only"
                        f.confidence = min(f.confidence, _W["handle_only"])
                        f.tier = 3
                        f.data["attribution"] = "handle-reuse: single source, may be a different person"
        # Records fetched for a DERIVED name are namesakes until proven otherwise.
        # "ashana Rajakaruna" is not the operator because a Wikidata search for a
        # surname-ish token returned him. Only records keyed on the original seed
        # can be about the subject.
        from .models import EVIDENCE_WEIGHT as _WE
        # A derived name that is itself CORROBORATED (two sources agree) is a real
        # identity, so records fetched for it are about the subject, not a namesake.
        corroborated_names = set()
        for f in result.findings:
            if (f.data or {}).get("class") == "name" and f.confidence >= 0.8:
                corroborated_names.add(str(f.data.get("value") or "").strip().lower())
        for f in result.findings:
            if f.kind == "record" and f.seed and f.seed.strip().lower() != seed.strip().lower():
                if f.seed.strip().lower() in corroborated_names:
                    continue  # records for a corroborated name are about the subject
                if f.confidence > _WE["handle_only"]:
                    f.evidence = "handle_only"
                    f.confidence = _WE["handle_only"]
                    f.tier = max(f.tier, 3)
                    f.data["attribution"] = "derived-name: namesake-possible"
                    f.title = "name match (unverified): " + str(f.title)[:70]

        # A NAME IS NOT AN IDENTITY (record arm). Every record-arm module is seeded by a
        # bare name, and a name is shared by many people ('Maria Garcia' is dozens of
        # academics). A record matched only by the name is a CANDIDATE until an
        # independent anchor corroborates it, so cap name-seed records at handle_only:
        # the dossier lists them to verify, never claims them as the subject. (Domain
        # seeds are exempt: a company record for a domain is the operator's own entity.)
        if seed_type == "name":
            from .models import EVIDENCE_WEIGHT as _WN
            for f in result.findings:
                # account and identity are as namesake-prone as record on a bare name:
                # "Asha N" matches a stranger's GitHub account exactly as it matches a
                # stranger's ORCID record. Cap all three at handle_only on a name seed.
                # Cap by KIND and by CLASS. identifiability() counts class in
                # ("phone","address") toward contact_exposure, and those can arrive as
                # kind="signal"; a bare name must not let a stranger's phone/address read
                # as the subject's (same class as the exposure kind, fix #22/#23).
                _cls = (f.data or {}).get("class")
                if (f.kind in ("record", "account", "identity", "exposure")
                        or _cls in ("phone", "address")) and f.confidence > _WN["handle_only"]:
                    f.evidence = "handle_only"
                    f.confidence = _WN["handle_only"]
                    f.tier = max(f.tier, 3)
                    f.data.setdefault("attribution", "name match: identity not established, verify")
                    f.title = "name match (unverified): " + str(f.title)[:70]

        # A HANDLE IS NOT A PERSON (record arm). wikidata/wikipedia accept a handle seed
        # and search the HANDLE STRING as if it were a name - 'torvalds' returns a Wikidata
        # entity for a possibly different Torvalds. Fix #2 capped this for name seeds only;
        # the handle guard above covers classes name/geo/employer/url/bio, NOT the record
        # classes (wikidata/wikipedia). So a handle seed could still surface a 1.0 record
        # about a stranger. Cap it identically, unless the record's value is a name already
        # corroborated by two independent sources in THIS run (then it is the subject).
        if seed_type == "handle":
            from .models import EVIDENCE_WEIGHT as _WH
            for f in result.findings:
                if f.kind == "record" and f.confidence > _WH["handle_only"]:
                    val = str((f.data or {}).get("value") or "").strip().lower()
                    if val and val in corroborated_names:
                        continue
                    f.evidence = "handle_only"
                    f.confidence = _WH["handle_only"]
                    f.tier = max(f.tier, 3)
                    f.data.setdefault("attribution", "handle match: identity not established, verify")
                    f.title = "handle match (unverified): " + str(f.title)[:70]

        result.skipped = list(dict.fromkeys(result.skipped))
        result.failures = list(dict.fromkeys(result.failures))
        sites_found = sum(1 for f in result.findings if f.kind == "account")
        result.stats = {
            "elapsed": round(stats.elapsed(), 1),
            "modules": max(0, stats.total - stats.ghost),
            "modules_unique": len(stats.by_name),
            "answered_unique": sum(1 for v in stats.by_name.values() if v == "ok"),
            "ok": stats.ok, "failed": stats.failed, "skipped": stats.skipped,
            "ghost": stats.ghost,
            "findings": len(result.findings),
            "requests": client.n_requests, "cached": client.n_cached,
            "sites_checked": sum(result.checked.values()) or sites_found,
            "checked_by_module": {k: v for k, v in sorted(result.checked.items()) if v},
            "sites_found": sites_found,
            "leads": len(seen),
            "max_leads": max_leads,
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
