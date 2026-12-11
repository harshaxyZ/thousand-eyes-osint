"""One email in, a dossier out.

The loop the brief asks for: every domain worker starts on the seed in parallel,
each finding becomes a claim with its proof, a proved identity fact becomes a new
question, and the questions are worked until the frontier is empty or the budget
is spent. Bounded at every step so it stays light on a laptop.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field

from .dossier_model import Dossier
from .http import Client
from .identity.graph import Lead, LeadGraph
from .identity.ledger import ProofLedger
from .workers import WorkerContext, ingest, run_specs, specs_for
from .workers.verify import verify_findings
from .workers.pagefields import attach as attach_page_fields
from .workers.profiles import enrich as enrich_profiles

EMAIL_ARMS = ["user_scanner", "github_commits", "gravatar", "pgp", "keyserver",
              "mail_posture", "hudsonrock", "xposedornot", "xposedornot_analytics", "leakcheck"]
HANDLE_ARMS = ["github", "keybase", "bluesky", "mastodon", "hackernews", "stackexchange",
               "telegram", "reddit", "npm", "gitlab", "dockerhub", "lichess", "devto",
               "steam", "codeberg", "namemc", "chess_com", "social_dorks"]
# Arms whose results are candidates from a search engine and must be fetched and checked
# before they can become a line (see workers/verify.py).
DORK_ARMS = {"social_dorks", "brave_dorks", "dorks"}
HEAVY_ARMS = ["wmn", "sherlock", "maigret"]
LEAK_ARMS = ["hudsonrock", "xposedornot", "xposedornot_analytics", "leakcheck"]
NAME_ARMS = ["wikidata", "wikipedia", "opensanctions", "orcid", "openalex",
             "semantic_scholar", "huggingface", "dorks", "bio_dorks",
             "mastodon_search", "bluesky_name", "brave"]
DOMAIN_ARMS = ["crtsh", "rdap", "urlscan", "internetdb", "hackertarget", "wayback"]

# The three 3029-host sweeps cost 45-70s together when they all finish. This is the most
# any single run will spend on them, so a default run stays a run and not a wait.
SWEEP_GRANT_MAX = 70.0
# Fetching each candidate profile is what turns a sweep hit into an account, and it is
# cheap (about a second each). Measured: without this reserve the sweep spent the whole
# budget and all nine candidates were dropped as "budget spent before this candidate" -
# a run that paid for the sweep and then threw its results away.
VERIFY_RESERVE = 14.0
# One page fetch per printed account, at most this many per run: a profile page is cheap
# (about a second) but a run has a budget and the account list can be long.
PAGE_READ_MAX = 12
# Seconds held back so the page reading actually runs. Without it the sweep and its
# verification spent the reserve and the pass read two fields out of twelve accounts.
PAGE_RESERVE = 8.0

PUBLIC_MAIL = {"gmail.com", "googlemail.com", "yahoo.com", "outlook.com", "hotmail.com",
               "live.com", "icloud.com", "protonmail.com", "proton.me", "aol.com",
               "gmx.com", "mail.com", "zoho.com", "yandex.com", "rediffmail.com"}

ARMS_FOR = {"handle": HANDLE_ARMS, "name": NAME_ARMS, "domain": DOMAIN_ARMS,
            "email": EMAIL_ARMS, "phone": ["phone_meta"]}


def _handle_from_email(email: str) -> str:
    local = (email.split("@")[0] or "").strip().lower()
    local = local.split("+")[0]
    return local if len(local) >= 3 else ""


@dataclass
class RunInfo:
    elapsed: float = 0.0
    arms_run: int = 0
    gaps: list = field(default_factory=list)
    stages: list = field(default_factory=list)


def _gap_list(results: dict) -> list:
    gaps = []
    for name, res in sorted(results.items()):
        if res is None:
            continue
        reason = res.error or res.skipped
        if reason:
            gaps.append(name + ": " + str(reason)[:120])
    return gaps


def _hook(emit, on_progress):
    """One progress hook, whether the caller passes a 2-arg emit or a 0-arg tick."""
    fn = emit or on_progress
    if fn is None:
        return None

    def call(stage, note=""):
        try:
            fn(stage, note)
        except TypeError:
            try:
                fn()
            except Exception:
                pass
        except Exception:
            pass
    return call


async def run_email(email: str, budget: float = 90.0, deep: bool = False,
                    emit=None, on_progress=None, include_adult: bool = False):
    """Run the whole pipeline for one address. Returns the Dossier.

    The run's own numbers (elapsed, arms, rounds, gaps) ride in `dossier.meta`, so a
    caller that only wants the dossier gets one object and nothing to unpack.
    """
    emit = _hook(emit, on_progress)
    email = (email or "").strip()
    started = time.time()
    deadline = started + max(20.0, float(budget))
    ledger = ProofLedger()
    graph = LeadGraph(max_nodes=120 if not deep else 400, max_depth=4 if deep else 3,
                      fanout=12)
    info = RunInfo()

    root = graph.add(Lead("email", email, depth=0, confidence=0.95, why="the seed"))
    handle = _handle_from_email(email)
    if handle:
        graph.add(Lead("handle", handle, depth=1, parent=root.label(),
                       why="email local part", confidence=0.7))
    domain = email.split("@")[-1].lower() if "@" in email else ""
    if domain and domain not in PUBLIC_MAIL:
        graph.add(Lead("domain", domain, depth=1, parent=root.label(),
                       why="email domain", confidence=0.9))

    ctx = None
    rounds = 0
    async with Client(timeout=12.0) as client:
        ctx = WorkerContext(client=client, ledger=ledger, graph=graph, deadline=deadline,
                            emit=emit, include_adult=bool(include_adult))
        ctx.say("seed", "email " + email)

        specs = specs_for(EMAIL_ARMS, "email")
        ctx.say("wave", "email arms (" + str(len(specs)) + ")")
        await run_specs(ctx, specs, email)
        for spec in specs:
            ingest(ctx, email, spec.name, ctx.results.get(spec.name), seed_type="email")

        # Breadth is wall-clock bound, so the sweep starts early rather than last. The
        # 3029-host sweep is the only arm that fills section 9, and launched after every
        # other arm it got 18s of a 90s run (measured): three sweeps in a row cannot fit in
        # what the light arms leave. A handle that proved itself against the address is
        # enough to start it, so from there it runs beside the handle arms, stops on its own
        # clock, and whatever came back is what gets verified and ingested.
        sweep_task, sweep_handle, sweep_finished = None, "", False

        async def _sweep_net(node_value: str, grant: float):
            heavy = specs_for(HEAVY_ARMS, "handle")
            ctx.say("sweep", node_value + " (" + str(len(heavy)) + " heavy arms, " +
                    str(int(grant)) + "s)")
            dl = min(deadline, time.time() + grant)

            # One connection pool per sweep. All three share a single pool of 64 otherwise,
            # and measured that way two of the three were still in flight at the deadline
            # and every candidate they had was thrown away (wmn: 10 findings, 0 kept).
            # Separate pools let them run beside each other instead of queueing behind each
            # other; the module still stops itself 3s before its own deadline, and the 3s
            # of grace keeps whatever it had already collected.
            async def one_arm(spec):
                async with Client(timeout=12.0) as own:
                    await run_specs(ctx, [spec], node_value, grant=grant, deadline=dl,
                                    client=own, grace=3.0)

            await asyncio.gather(*[one_arm(s) for s in heavy])

        async def _finish_sweep(node_value: str):
            heavy = specs_for(HEAVY_ARMS, "handle")
            names = [c.value for c in ledger.claims("full_name")]
            for spec in heavy:
                res = ctx.results.get(spec.name)
                # A sweep returns candidates. Three of 14 on a real handle were a 404 that
                # echoed the handle, a site answering 200 for anything, and two
                # username-availability endpoints. Only a page that names the handle in its
                # own title becomes an account.
                kept, dropped = await verify_findings(
                    ctx, getattr(res, "findings", []) or [], node_value,
                    names=names, email=email)
                if res is not None:
                    res.findings = kept
                if dropped:
                    ctx.say("verify", "%s: %d profile%s, %d dropped (%s)" % (
                        spec.name, len(kept), "" if len(kept) == 1 else "s",
                        len(dropped), dropped[0][1][:60]))
                ingest(ctx, node_value, spec.name, res, seed_type="handle")

        early = [h for h in sorted(ctx.email_keyed_handles) if h.lower() != handle.lower()]
        if early and ctx.remaining() > 40.0:
            sweep_handle = early[0]
            g = max(20.0, min(SWEEP_GRANT_MAX,
                              ctx.remaining() - 4.0 - VERIFY_RESERVE - PAGE_RESERVE))
            sweep_task = asyncio.create_task(_sweep_net(sweep_handle, g))

        while ctx.remaining() > 6.0 and rounds < 3:
            rounds += 1
            frontier = [n for n in graph.frontier()
                        if n.kind in ("handle", "name", "domain", "phone")]
            if not frontier:
                break
            for node in frontier:
                arms = list(ARMS_FOR.get(node.kind, []))
                specs = specs_for(arms, node.kind)
                if not specs:
                    graph.expand(node, [])
                    continue
                left = ctx.remaining()
                if left <= 6.0:
                    break
                hop_deadline = min(deadline, time.time() + max(8.0, left / max(1, len(frontier))))
                saved = ctx.deadline
                ctx.deadline = hop_deadline
                ctx.say(node.kind, node.value + " (" + str(len(specs)) + " arms)")
                await run_specs(ctx, specs, node.value)
                for spec in specs:
                    res = ctx.results.get(spec.name)
                    if spec.name in DORK_ARMS:
                        names = [c.value for c in ledger.claims("full_name")]
                        kept, dropped = await verify_findings(
                            ctx, getattr(res, "findings", []) or [], node.value,
                            names=names, email=email)
                        if res is not None:
                            res.findings = kept
                        if kept or dropped:
                            ctx.say("verify", "%s: %d kept, %d dropped" % (
                                spec.name, len(kept), len(dropped)))
                    ingest(ctx, node.value, spec.name, res, seed_type=node.kind)
                ctx.deadline = saved
                # Profile fields next, and always before any sweep: the structured facts an
                # account publishes about its owner are the only thing that fills sections
                # 3/4/5/6/10/11, they cost about a second, and a run that spends its whole
                # budget on a 3000-host sweep before asking has bought one section with five.
                if node.kind == "handle":
                    done = ctx.profiles_done
                    targets = [node.value]
                    # The handle this hop was named for is often not the handle the person
                    # actually uses: the local part of an address is a guess, while a
                    # commit authored by the address names the real account. Ask every
                    # handle this hop turned up, or the run reads no profile at all.
                    for c in ledger.claims("account"):
                        _, _, h = c.value.partition(":")
                        h = h.strip()
                        if h and h.lower() not in {t.lower() for t in targets}:
                            targets.append(h)
                    for h in targets[:3]:
                        if h.lower() in done:
                            continue
                        done.add(h.lower())
                        n = await enrich_profiles(
                            ctx, h, email_keyed=h.lower() in ctx.email_keyed_handles)
                        ctx.say("profiles", h + " -> " + str(n) + " field claims")
                        if ctx.remaining() <= 12.0:
                            break
                # The 3029-host sweep fills section 9 and costs 50-70s, so it goes last with
                # whatever is left rather than first with everything: measured, running it
                # first on a 100s budget left no time for profiles or the 17 cheap arms.
                # A sweep on the local part of the address sweeps a guess: "subject12345"
                # is not a handle anyone uses. When the hop has turned up a real one, the
                # 3029 hosts are worth spending on that instead.
                guessed = node.value.lower() == handle.lower()
                if node.kind == "handle" and not guessed and (deep or ctx.remaining() > 12.0):
                    if sweep_task is not None and node.value.lower() == sweep_handle.lower():
                        await sweep_task          # launched right after the email wave
                    elif sweep_task is None:
                        grant = max(15.0, min(SWEEP_GRANT_MAX,
                                              ctx.remaining() - 4.0 - VERIFY_RESERVE))
                        await _sweep_net(node.value, grant)
                    await _finish_sweep(node.value)
                    sweep_finished = True
                # The wildfire: every account this hop resolved is a new handle to ask
                # about, and a handle is what the social and professional sections are made
                # of. Without this the graph expanded nothing and the run stopped at the seed.
                children = []
                if node.kind == "handle":
                    for c in ledger.claims("account"):
                        platform, _, h = c.value.partition(":")
                        h = h.strip()
                        if not h or h.lower() == node.value.lower():
                            continue
                        children.append(Lead("handle", h, why=platform.strip() +
                                             " account found for " + node.value,
                                             confidence=max(0.6, c.confidence)))
                graph.expand(node, children)

    # A sweep launched on the proved handle finishes even when no graph node ever carried
    # that handle: the run paid for it, so its candidates are verified and ingested here
    # rather than dropped on the floor when the hop loop ends.
    if ctx is not None and sweep_task is not None and not sweep_finished:
        try:
            await sweep_task
        except Exception:
            pass
        await _finish_sweep(sweep_handle)
        sweep_finished = True

    # Page reading, last: the accounts are settled by now, and each one that has a public
    # page gets that page read once so the dossier can print what it states under the
    # account instead of stopping at the handle.
    if ctx is not None:
        try:
            n = await attach_page_fields(ctx, limit=PAGE_READ_MAX)
            if n:
                ctx.say("pages", str(n) + " profile field" + ("" if n == 1 else "s") + " read")
        except Exception as exc:
            ctx.say("pages", "skipped: " + type(exc).__name__ + " - " + str(exc)[:60])

    info.elapsed = round(time.time() - started, 1)
    info.arms_run = len(ctx.results) if ctx else 0
    info.gaps = _gap_list(ctx.results if ctx else {})
    # A dossier with no leak section cannot tell a reader whether the check ran and came
    # back clean, or never ran. The count and the names go in the meta so the page can say
    # which, without inventing a line for a section that has no finding.
    leak_checked, leak_hits = [], []
    for name in LEAK_ARMS:
        res = (ctx.results if ctx else {}).get(name)
        if res is None or res.error or res.skipped:
            continue
        leak_checked.append(name)
        if getattr(res, "findings", None):
            leak_hits.append(name)
    meta = {"elapsed": info.elapsed, "arms_run": info.arms_run,
            "leak_sources_checked": leak_checked, "leak_sources_with_findings": leak_hits,
            "graph": graph.stats(), "ledger": ledger.stats(), "gaps": info.gaps,
            "rounds": rounds, "budget": budget}
    return Dossier.from_ledger(ledger, seed_email=email, meta=meta)


async def run_email_info(email: str, budget: float = 90.0, deep: bool = False,
                         emit=None, on_progress=None):
    """Same run, returning (dossier, RunInfo) for callers that want the counters."""
    dossier = await run_email(email, budget=budget, deep=deep, emit=emit,
                              on_progress=on_progress)
    info = RunInfo(elapsed=(dossier.meta or {}).get("elapsed", 0.0),
                   arms_run=(dossier.meta or {}).get("arms_run", 0),
                   gaps=(dossier.meta or {}).get("gaps", []))
    return dossier, info
