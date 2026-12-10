"""One email in, a dossier out.

The loop the brief asks for: every domain worker starts on the seed in parallel,
each finding becomes a claim with its proof, a proved identity fact becomes a new
question, and the questions are worked until the frontier is empty or the budget
is spent. Bounded at every step so it stays light on a laptop.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from .dossier_model import Dossier
from .http import Client
from .identity.graph import Lead, LeadGraph
from .identity.ledger import ProofLedger
from .workers import WorkerContext, ingest, run_specs, specs_for
from .workers.profiles import enrich as enrich_profiles

EMAIL_ARMS = ["user_scanner", "github_commits", "gravatar", "pgp", "keyserver",
              "mail_posture", "hudsonrock", "xposedornot", "xposedornot_analytics", "leakcheck"]
HANDLE_ARMS = ["github", "keybase", "bluesky", "mastodon", "hackernews", "stackexchange",
               "telegram", "reddit", "npm", "gitlab", "dockerhub", "lichess", "devto",
               "steam", "codeberg", "namemc", "chess_com"]
HEAVY_ARMS = ["wmn", "sherlock", "maigret"]
NAME_ARMS = ["wikidata", "wikipedia", "opensanctions", "orcid", "openalex",
             "semantic_scholar", "huggingface", "dorks", "bio_dorks",
             "mastodon_search", "bluesky_name", "brave"]
DOMAIN_ARMS = ["crtsh", "rdap", "urlscan", "internetdb", "hackertarget", "wayback"]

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
                    emit=None, on_progress=None):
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
                            emit=emit)
        ctx.say("seed", "email " + email)

        specs = specs_for(EMAIL_ARMS, "email")
        ctx.say("wave", "email arms (" + str(len(specs)) + ")")
        await run_specs(ctx, specs, email)
        for spec in specs:
            ingest(ctx, email, spec.name, ctx.results.get(spec.name), seed_type="email")

        while ctx.remaining() > 6.0 and rounds < 3:
            rounds += 1
            frontier = [n for n in graph.frontier()
                        if n.kind in ("handle", "name", "domain", "phone")]
            if not frontier:
                break
            for node in frontier:
                arms = list(ARMS_FOR.get(node.kind, []))
                heavy = []
                # The 3029-host sweep is what fills section 9, so it runs on a handle
                # whenever the run can afford it, sequentially and FIRST: measured ~50-70s
                # for the three sweeps, and squeezing them to 12s at the end of a hop is
                # how a real account list turns into a timeout.
                if node.kind == "handle" and (deep or ctx.remaining() > 45.0):
                    heavy = specs_for(HEAVY_ARMS, node.kind)
                specs = specs_for(arms, node.kind)
                if not specs and not heavy:
                    graph.expand(node, [])
                    continue
                if heavy:
                    grant = max(20.0, min(70.0, ctx.remaining() - 12.0))
                    ctx.say(node.kind, node.value + " sweep (" + str(len(heavy)) +
                            " heavy arms, " + str(int(grant)) + "s)")
                    await run_specs(ctx, heavy, node.value, grant=grant, sequential=True)
                    for spec in heavy:
                        ingest(ctx, node.value, spec.name, ctx.results.get(spec.name),
                               seed_type=node.kind)
                left = ctx.remaining()
                if left <= 6.0:
                    break
                hop_deadline = min(deadline, time.time() + max(8.0, left / max(1, len(frontier))))
                saved = ctx.deadline
                ctx.deadline = hop_deadline
                ctx.say(node.kind, node.value + " (" + str(len(specs)) + " arms)")
                await run_specs(ctx, specs, node.value)
                for spec in specs:
                    ingest(ctx, node.value, spec.name, ctx.results.get(spec.name),
                           seed_type=node.kind)
                ctx.deadline = saved
                # Profile fields: the structured facts the account publishes about its
                # owner. This is what fills sections 3/4/5/6/10 instead of only listing
                # accounts, and it runs for every handle hop the run can afford.
                if node.kind == "handle":
                    n = await enrich_profiles(ctx, node.value,
                                              email_keyed=node.value.lower() in ctx.email_keyed_handles)
                    ctx.say("profiles", node.value + " -> " + str(n) + " field claims")
                graph.expand(node, [])

    info.elapsed = round(time.time() - started, 1)
    info.arms_run = len(ctx.results) if ctx else 0
    info.gaps = _gap_list(ctx.results if ctx else {})
    meta = {"elapsed": info.elapsed, "arms_run": info.arms_run,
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
