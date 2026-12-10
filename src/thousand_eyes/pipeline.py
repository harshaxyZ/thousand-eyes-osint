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


async def run_email(email: str, budget: float = 90.0, deep: bool = False,
                    emit=None) -> tuple:
    """Run the whole pipeline for one address. Returns (dossier, run info)."""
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
                if deep and node.kind == "handle":
                    arms += HEAVY_ARMS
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
                    ingest(ctx, node.value, spec.name, ctx.results.get(spec.name),
                           seed_type=node.kind)
                ctx.deadline = saved
                graph.expand(node, [])

    info.elapsed = round(time.time() - started, 1)
    info.arms_run = len(ctx.results) if ctx else 0
    info.gaps = _gap_list(ctx.results if ctx else {})
    meta = {"elapsed": info.elapsed, "arms_run": info.arms_run,
            "graph": graph.stats(), "ledger": ledger.stats(), "gaps": info.gaps,
            "rounds": rounds, "budget": budget}
    return Dossier.from_ledger(ledger, seed_email=email, meta=meta), info
