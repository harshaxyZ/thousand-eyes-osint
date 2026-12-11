"""The new run: one email in, the graph drives the search and the graph prints.

This is the migration shape, and it is deliberately narrow. Everything that decides *what
to ask next* moves to the new engine - the investigation graph, the scheduler, the budget,
the measured yield - and so does the record of what was found: every field claim lives on
the investigation (`Investigation.claims`), and the dossier is built from it. The arms, the
verification and the field model are unchanged, so the output can still be compared line
for line against the old pipeline, which is the only honest way to know a refactor did not
quietly change the product.

What is different underneath:

  * There is no wave. Jobs are (node, arm) pairs in one queue ordered by measured yield, and
    a job that confirms a node adds new jobs while the run is in flight. That is the
    wildfire, and it is the same code path for the first hop and the fifth.
  * Every arm result is recorded as evidence on a node, with its url and the flag that says
    whether the source is keyed to the email. The graph knows what is proved; the scheduler
    reads that to decide what is worth asking next.
  * The budget is one object with named reserves, so the page reading cannot be starved by
    a sweep again.
"""

from __future__ import annotations

import asyncio
import time

from ..dossier_model import Dossier
from ..http import Client
from ..identity.graph import Lead, LeadGraph
from ..workers import WorkerContext, ingest, run_specs, specs_for
from ..workers.mapping import handle_of, platform_of
from ..workers.pagefields import attach as attach_page_fields
from ..workers.profiles import enrich as enrich_profiles
from ..workers.verify import keyed_avatars, verify_findings
from .budget import Budget
from .domains import LEAD_DISCOUNT, domain_of, may_expand, prior
from .evidence import Evidence
from .graph import Investigation
from .scheduler import Job, Scheduler

EMAIL_ARMS = ["user_scanner", "github_commits", "gravatar", "pgp", "keyserver",
              "mail_posture", "hudsonrock", "xposedornot", "xposedornot_analytics", "leakcheck"]
HANDLE_ARMS = ["github", "keybase", "bluesky", "mastodon", "hackernews", "stackexchange",
               "telegram", "reddit", "npm", "gitlab", "dockerhub", "lichess", "devto",
               "steam", "codeberg", "namemc", "chess_com", "social_dorks"]
NAME_ARMS = ["wikidata", "wikipedia", "opensanctions", "orcid", "openalex",
             "semantic_scholar", "huggingface", "dorks", "bio_dorks",
             "mastodon_search", "bluesky_name", "brave"]
DOMAIN_ARMS = ["crtsh", "rdap", "urlscan", "internetdb", "hackertarget", "wayback"]
HEAVY_ARMS = ["wmn", "sherlock", "maigret"]
DORK_ARMS = {"social_dorks", "brave_dorks", "dorks"}
ARMS_FOR = {"handle": HANDLE_ARMS, "name": NAME_ARMS, "domain": DOMAIN_ARMS,
            "email": EMAIL_ARMS, "phone": ["phone_meta"]}

MAX_JOBS = 90
PAGE_RESERVE = 8.0
# The clock he asked for is 120s, and the dossier has to be on screen by 110 so the last ten
# seconds are the person reading, not the tool thinking. A budget at or under this renders
# whenever its own queue drains, which is usually well before the clock.
RENDER_AT = 110.0

# What an arm needs, declared, so a default slice cannot cut it in half. Measured: the
# registration check answers in about 25s, and the dork arms make several requests plus
# verification. A sweep sets its own grant inside the job; the slice must not be shorter.
#
# user_scanner gets no slice of its own: it gets whatever is left of the run. It is one
# job, it is the biggest account source there is, and it has its own 200s internal timeout.
# A 34s slice was cutting it on slow runs, and because its findings are the whole
# registration list, one cut costs every one of those lines at once - a loss that looks
# random rather than explainable. Everything else keeps its protected slice.
SLICE_OF = {"user_scanner": float("inf")}
DORK_SLICE = 25.0
HEAVY_SLICE = 45.0
# The constants above are sized for the 82s clock the engine was measured on. A longer
# budget must lengthen them or the extra seconds just feed the lanes that already finish
# first; it must not shorten them either, or a 90s run loses sweeps it used to finish.
SLICE_SCALE_AT = 82.0
SLICE_SCALE_MAX = 1.45


def _slice_scale(sched_seconds: float) -> float:
    return max(1.0, min(SLICE_SCALE_MAX, float(sched_seconds) / SLICE_SCALE_AT))


def _handle_from_email(email: str) -> str:
    local = (email.split("@")[0] or "").strip().lower().split("+")[0]
    return local if len(local) >= 3 else ""


def _host(url: str) -> str:
    from urllib.parse import urlsplit
    try:
        h = (urlsplit(str(url or "")).hostname or "").lower()
    except Exception:
        return ""
    if h.startswith("www."):
        h = h[4:]
    return h if "." in h else ""


def link_nodes(node_label: str, claims) -> list:
    """Profile links as graph leads: (kind, value, url) for each one worth following.

    A profile that publishes a homepage names a domain; one that publishes a linked account
    names a handle. Both are leads - the page is the evidence that the link is there, not
    evidence that the account is this person's - so they carry the profile url and stay
    unconfirmed until something independent confirms them.
    """
    out = []
    for field, value, url in claims:
        v = " ".join(str(value or "").split()).strip()
        if not v:
            continue
        if field == "history" and v.lower().startswith("homepage "):
            host = _host(v.split(None, 1)[1] if " " in v else "")
            if host:
                out.append(("domain", host, url))
        elif field == "social" and " " not in v and 2 <= len(v) < 40:
            out.append(("handle", v.lstrip("@"), url))
    return out


def _evidence_for(finding, module: str, seed_type: str) -> Evidence:
    """One finding, as evidence: the url it came from and whether the source keys on it."""
    # Keyed to the address means: an arm that was asked about the address itself found
    # this, so the address is what it answers to. That is the same rule ingest uses to
    # decide a handle is the subject's own, and it is why one such finding is enough.
    keyed = seed_type == "email"
    return Evidence(source=str(getattr(finding, "source", "") or module),
                    url=str(getattr(finding, "url", "") or ""),
                    snippet=str(getattr(finding, "snippet", "") or ""),
                    email_keyed=keyed)


async def investigate(email: str, budget: float = 90.0, emit=None, on_progress=None,
                      include_adult: bool = False, deep: bool = False) -> Dossier:
    """Run the whole investigation and return the dossier the old pipeline would print."""
    emit = emit or on_progress or (lambda *a, **k: None)
    email = (email or "").strip()
    b = Budget(seconds=max(20.0, float(budget)))
    b.reserve("pages", PAGE_RESERVE)
    legacy = LeadGraph(max_nodes=120, max_depth=3, fanout=12)
    inv = Investigation(seed=email)
    # The queue's clock is the run's clock minus the reserves. A scheduler that can spend
    # the last second leaves the page reading with nothing, which is exactly how the old
    # pipeline lost its fields; here the reserves are subtracted before the first job runs.
    from .budget import Budget as _B
    render_at = min(b.seconds, RENDER_AT)
    sched_seconds = max(10.0, render_at - PAGE_RESERVE)
    scale = _slice_scale(sched_seconds)
    sched_budget = _B(seconds=sched_seconds, started_at=b.started_at)
    sched = Scheduler(sched_budget, max_workers=6, floor=1.5,
                      slice_seconds=15.0 * scale, min_slice=5.0, max_per_node=3,
                      on_progress=lambda arm, state, node: emit(arm, state, node))
    queued = set()          # (node label, arm) already asked
    expanded = {"handle": 0, "name": 0, "domain": 0}   # nodes of each kind asked about
    heavy_launched = {"done": False}

    async with Client(timeout=12.0) as client:
        ctx = WorkerContext(client=client, ledger=inv.claims, graph=legacy,
                            deadline=b.started_at + b.seconds, emit=emit,
                            include_adult=bool(include_adult))
        seed = inv.add("email", email, why="the seed", confidence=0.95)
        local = _handle_from_email(email)
        guess = inv.add("handle", local, why="email local part", parent=seed.label,
                        confidence=0.7) if local else None

        def enqueue(node, arms, why="", discount=1.0):
            specs = specs_for(arms, node.kind)
            for spec in specs:
                key = (node.label, spec.name)
                if key in queued or len(queued) >= MAX_JOBS:
                    continue
                queued.add(key)
                sched.add(Job(node=node.label, arm=spec.name,
                              run=_make_job(ctx, inv, node, spec, emit),
                              score=prior(spec.name) * discount,
                              domain=domain_of(spec.name),
                              slice=DORK_SLICE * scale if spec.name in DORK_ARMS
                              else SLICE_OF.get(spec.name, 0.0)))

        def _make_job(ctx, inv, node, spec, emit):
            async def job():
                res = await spec.fn(ctx.client, node.value)
                if spec.name in DORK_ARMS:
                    names = [c.value for c in inv.claims.claims("full_name")]
                    kept, dropped = await verify_findings(
                        ctx, getattr(res, "findings", []) or [], node.value,
                        names=names, email=email)
                    if res is not None:
                        res.findings = kept
                    if dropped:
                        emit("verify", spec.name, str(len(kept)) + " kept, " +
                             str(len(dropped)) + " dropped")
                hits = ingest(ctx, node.value, spec.name, res, seed_type=node.kind)
                _record(inv, node, spec.name, res, node.kind)
                return hits
            return job

        def _record(inv, node, module, res, seed_type):
            """Every finding becomes a node with its evidence. This is what the graph spreads on."""
            for f in (getattr(res, "findings", []) or []):
                data = f.data or {}
                cls = str(data.get("class") or "")
                if f.kind == "account":
                    handle = str(handle_of(f) or data.get("value") or "").strip().lstrip("@")
                    if not handle:
                        continue
                    why = str(platform_of(f) or module) + " account for " + node.value
                    child = inv.add("handle", handle, why=why, parent=node.label,
                                    confidence=float(getattr(f, "confidence", 0.5) or 0.5))
                    child.add("handle", handle, _evidence_for(f, module, seed_type))
                elif cls == "name" and str(data.get("value") or "").strip():
                    name = str(data["value"]).strip()
                    child = inv.add("name", name, why=module + " named " + node.value,
                                    parent=node.label, confidence=0.6)
                    child.add("name", name, _evidence_for(f, module, seed_type))

        def _expand():
            """Turn newly confirmed nodes into new jobs. This is the only expansion path.

            A name is the one lead that may be looked up before it is confirmed: a name is a
            search key, not a line, and what the arms find still has to pass the gate. Every
            other kind has to be confirmed first, so a guess never spends the clock.
            """
            for n in inv.frontier(("email", "handle", "name", "domain", "phone")):
                parent = inv.nodes.get(n.parent)
                if not may_expand(n, expanded, parent_confirmed=bool(parent and parent.confirmed())):
                    n.expanded = True
                    continue
                arms = ARMS_FOR.get(n.kind, [])
                if not arms:
                    n.expanded = True
                    continue
                if n.kind in expanded:
                    expanded[n.kind] += 1
                n.expanded = True
                enqueue(n, arms, discount=1.0 if n.confirmed() else LEAD_DISCOUNT)
                if n.kind == "handle":
                    _profile_job(n)
                    _heavy_job(n)

        def _profile_job(node):
            key = (node.label, "profiles")
            if key in queued:
                return
            queued.add(key)

            async def job():
                before = {(c.field, c.value) for f in inv.claims.fields()
                          for c in inv.claims.claims(f)}
                n = await enrich_profiles(ctx, node.value,
                                          email_keyed=node.value.lower() in ctx.email_keyed_handles)
                fresh = [(c.field, c.value, (c.urls() or [""])[0])
                         for f in inv.claims.fields() for c in inv.claims.claims(f)
                         if (c.field, c.value) not in before]
                for kind, value, url in link_nodes(node.label, fresh):
                    child = inv.add(kind, value, why="link on " + node.label,
                                    parent=node.label, confidence=0.6)
                    child.add(kind, value, Evidence(source="profiles", url=url,
                                                    snippet="published on " + node.value,
                                                    email_keyed=False))
                emit("profiles", node.value, str(n) + " field claims")
                return int(n or 0)
            sched.add(Job(node=node.label, arm="profiles", run=job, score=0.8, domain="personal"))

        def _heavy_job(node):
            if heavy_launched["done"]:
                return
            heavy_launched["done"] = True
            for arm in HEAVY_ARMS:
                spec = specs_for([arm], "handle")
                if not spec:
                    continue
                s = spec[0]
                key = (node.label, s.name)
                if key in queued:
                    continue
                queued.add(key)

                async def job(s=s, node=node):
                    if not ctx.keyed_avatars:
                        # The images this run can key an account to: the address's Gravatar
                        # and the avatar of every handle proved from it. Fetched once, and
                        # only when a sweep is about to produce candidates to match them to.
                        ctx.keyed_avatars = await keyed_avatars(ctx, email,
                                                               ctx.email_keyed_handles)
                    # A sweep has its own connection pool and its own published deadline.
                    # Without the grant it self-deadlines at 280s and one sweep arm can
                    # outlive the whole run - measured, the first migration run overran an
                    # 80s budget by 40s because of exactly this.
                    # Capped well below the run, not at it: a sweep that is allowed to use
                    # everything leaves the page reading and the last hops with nothing,
                    # which is the bug the old pipeline had. Measured: an uncapped grant
                    # here made an 80s run end at 89s with zero fields read.
                    g = max(6.0, min(HEAVY_SLICE * scale, sched_budget.available() - 2.0))
                    async with Client(timeout=12.0) as own:
                        await run_specs(ctx, [s], node.value, grant=g,
                                        deadline=time.time() + g, client=own, grace=3.0)
                    res = ctx.results.get(s.name)
                    names = [c.value for c in inv.claims.claims("full_name")]
                    kept, dropped = await verify_findings(
                        ctx, getattr(res, "findings", []) or [], node.value,
                        names=names, email=email)
                    if res is not None:
                        res.findings = kept
                    if dropped:
                        emit("verify", s.name, str(len(kept)) + " kept, " +
                             str(len(dropped)) + " dropped")
                    hits = ingest(ctx, node.value, s.name, res, seed_type="handle")
                    _record(inv, node, s.name, res, "handle")
                    return hits
                sched.add(Job(node=node.label, arm=s.name, run=job, score=prior(s.name),
                              domain="social", slice=HEAVY_SLICE * scale))

        # The seed's own arms start immediately; the local-part handle is a guess, so it
        # waits until something proves a handle rather than sweeping a guess for 60 seconds.
        enqueue(seed, EMAIL_ARMS)
        _expand()
        if guess is not None and guess.confirmed():
            _expand()

        # The loop: run the queue, and whenever it drains, look at the graph again. A job
        # that confirmed something has already added its nodes, so this is where the
        # wildfire continues from.
        for _round in range(6):
            out = await sched.run()
            before = len(queued)
            _expand()
            if len(queued) == before or sched_budget.expired(2.0):
                break
        emit("run", "queue", str(out.get("done")) + " jobs, " + str(len(queued)) + " queued")

        # Page reading gets its reserve, so it happens even when the sweeps ran long.
        n_fields = 0
        try:
            n_fields = await attach_page_fields(ctx, limit=12)
        except Exception as exc:
            emit("pages", "skipped", type(exc).__name__)

    elapsed = round(b.spent(), 1)
    gaps = list(sched.gaps)
    for name, st in (out.get("arms") or {}).items():
        if st["runs"] and not st["hits"]:
            pass  # a quiet arm is not a gap; only refusals are
    meta = {"elapsed": elapsed, "jobs": out.get("done"), "queued": len(queued),
            "graph": inv.stats(), "ledger": inv.claims.stats(), "gaps": gaps,
            "expanded": dict(expanded),
            "eta": out.get("eta"), "fields_read": n_fields,
            "domains": out.get("lanes"),
            "cut": out.get("cut"), "node_seconds": out.get("nodes"),
            "yield": {k: round(v["hits"] / v["seconds"], 3)
                      for k, v in (out.get("arms") or {}).items() if v["seconds"]},
            "budget": b.to_dict()}
    return Dossier.from_investigation(inv, seed_email=email, meta=meta)
