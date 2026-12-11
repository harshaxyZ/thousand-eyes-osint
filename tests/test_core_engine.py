"""The new engine's own rules: what is proved, how the graph spreads, what the clock owes."""

import asyncio
import time

import pytest

from thousand_eyes.core import Budget, Evidence, Investigation, Job, Scheduler
from thousand_eyes.core.evidence import independent, proved


def ev(source, url, snippet="", keyed=False):
    return Evidence(source=source, url=url, snippet=snippet, email_keyed=keyed)


# -- the gate ---------------------------------------------------------------

def test_two_sources_on_one_site_are_one_source():
    evs = [ev("a", "https://github.com/x"), ev("b", "https://docs.github.com/y")]
    assert proved(evs) is False
    assert len(independent(evs)) == 1


def test_two_independent_sites_prove_it():
    assert proved([ev("a", "https://github.com/x"), ev("b", "https://reddit.com/user/x")]) is True


def test_one_source_keyed_to_the_email_proves_it():
    assert proved([ev("user_scanner", "https://site.test/reg", keyed=True)]) is True


# -- the graph --------------------------------------------------------------

def test_a_lead_is_not_a_fact_until_it_is_proved():
    inv = Investigation(seed="a@b.com")
    n = inv.add("handle", "somebody", why="email local part")
    n.add("handle", "somebody", ev("wmn", "https://site.test/somebody"))
    assert n.confirmed() is False
    n.add("handle", "somebody", ev("sherlock", "https://other.test/somebody"))
    assert n.confirmed() is True
    assert inv.stats()["confirmed"] == 1


def test_the_same_lead_from_two_directions_is_one_node():
    inv = Investigation(seed="a@b.com")
    inv.add("handle", "somebody", why="from the email")
    n = inv.add("handle", "SomeBody", why="from a commit")
    assert len(inv.nodes) == 1
    assert "from a commit" in n.why


def test_confidence_rises_with_independent_evidence_and_not_with_repeats():
    inv = Investigation(seed="a@b.com")
    n = inv.add("profile", "https://github.com/x")
    c = n.add("bio", "engineer", ev("github", "https://github.com/x"))
    first = c.confidence()
    c.add(ev("github", "https://github.com/x"))          # same site, same url
    assert c.confidence() == first
    c.add(ev("dork", "https://reddit.com/user/x"))
    assert c.confidence() > first


def test_the_frontier_never_offers_an_expanded_node():
    inv = Investigation(seed="a@b.com")
    n = inv.add("handle", "somebody", confidence=0.9)
    assert [x.label for x in inv.frontier()] == [n.label]
    n.expanded = True
    assert inv.frontier() == []


def test_an_unknown_node_kind_is_refused():
    inv = Investigation(seed="a@b.com")
    with pytest.raises(ValueError):
        inv.add("vibe", "x")


def test_the_snapshot_contains_only_proved_nodes():
    inv = Investigation(seed="a@b.com")
    good = inv.add("handle", "proved")
    good.add("handle", "proved", ev("a", "https://one.test/x", keyed=True))
    bad = inv.add("handle", "unproved")
    bad.add("handle", "unproved", ev("a", "https://one.test/y"))
    snap = inv.snapshot()
    assert [n["value"] for n in snap["nodes"]] == ["proved"]


# -- the clock --------------------------------------------------------------

def test_a_reserve_is_not_available_to_anyone_else():
    b = Budget(seconds=100.0, started_at=time.time() - 90.0)     # 10s left
    b.reserve("pages", 6.0)
    assert b.available("sweep") == pytest.approx(4.0, abs=0.2)
    assert b.available("pages") == pytest.approx(10.0, abs=0.2)


def test_eta_falls_as_work_completes():
    b = Budget(seconds=100.0, started_at=time.time() - 50.0)     # 50s spent
    assert b.eta(0, 10) > 40.0
    assert b.eta(5, 10) == pytest.approx(50.0, abs=1.0)


# -- the queue --------------------------------------------------------------

def test_the_highest_scoring_job_runs_first():
    order = []

    async def make(name):
        order.append(name)

    async def main():
        b = Budget(seconds=5.0)
        s = Scheduler(b, max_workers=1)
        s.add(Job("n", "slow", lambda: make("slow"), score=0.1))
        s.add(Job("n", "fast", lambda: make("fast"), score=0.9))
        await s.run()
        return order

    assert asyncio.run(main()) == ["fast", "slow"]


def test_a_failing_job_becomes_a_gap_and_the_run_continues():
    ran = []

    async def boom():
        raise RuntimeError("refused")

    async def fine():
        ran.append("fine")
        return 2

    async def main():
        b = Budget(seconds=5.0)
        s = Scheduler(b, max_workers=2)
        s.add(Job("n", "boom", boom, score=0.9))
        s.add(Job("n", "fine", fine, score=0.8))
        return await s.run()

    out = asyncio.run(main())
    assert ran == ["fine"]
    assert any(g.startswith("boom: RuntimeError") for g in out["gaps"])
    assert out["arms"]["fine"]["hits"] == 2


def test_an_arm_that_never_confirms_sinks_but_still_runs():
    b = Budget(seconds=5.0)
    s = Scheduler(b)
    assert s.yield_of("unseen") == 0.5
    s.ran["dead"] = {"runs": 9, "hits": 0, "seconds": 30.0}
    s.ran["live"] = {"runs": 9, "hits": 6, "seconds": 30.0}
    assert s.yield_of("dead") < s.yield_of("live")


# -- domains ----------------------------------------------------------------

def test_every_arm_in_the_pipeline_belongs_to_exactly_one_domain():
    from thousand_eyes.core.domains import DOMAINS, domain_of, orphans
    from thousand_eyes.pipeline import (DOMAIN_ARMS, EMAIL_ARMS, HANDLE_ARMS, HEAVY_ARMS,
                                        LEAK_ARMS, NAME_ARMS)

    arms = set(EMAIL_ARMS + HANDLE_ARMS + HEAVY_ARMS + LEAK_ARMS + NAME_ARMS + DOMAIN_ARMS)
    assert orphans(sorted(arms)) == []
    for a in arms:
        assert domain_of(a) in DOMAINS


def test_a_domain_worker_gets_the_arms_it_owns():
    from thousand_eyes.core.domains import jobs_for
    got = jobs_for("handle", ["github", "wmn", "social_dorks"])
    assert ("github", "social") in [(a, d) for a, d, _s in got]
    assert ("social_dorks", "personal") in [(a, d) for a, d, _s in got]


def test_a_measured_dead_arm_starts_below_a_productive_one():
    from thousand_eyes.core.domains import prior
    assert prior("maigret") < prior("github_commits")
    assert prior("maigret") < prior("user_scanner")


def test_the_cli_runs_the_new_engine_by_default_and_keeps_the_old_one():
    from thousand_eyes.cli import build_parser
    a = build_parser().parse_args(["someone@example.com", "--engine", "v2"])
    assert a.engine == "v2"
    # the graph engine is what he gets when he just runs the tool
    assert build_parser().parse_args(["someone@example.com"]).engine == "v2"
    assert build_parser().parse_args(
        ["someone@example.com", "--engine", "classic"]).engine == "classic"


def test_a_spent_budget_starts_no_new_job():
    ran = []

    async def job():
        ran.append(1)
        return 1

    async def main():
        b = Budget(seconds=1.0, started_at=time.time() - 5.0)      # already spent
        s = Scheduler(b, max_workers=2, floor=1.5)
        s.add(Job("n", "a", job))
        return await s.run()

    out = asyncio.run(main())
    assert ran == []
    assert out["done"] == 0
    assert out["left"] == 1


# -- the scheduler's clock --------------------------------------------------
#
# The slice lives in the scheduler and is worked out at dequeue. These rules are the ones a
# run can be lost without: a late job cannot carry the run past its budget, a job that needs
# its seconds keeps them, a cut job is not charged as a miss, and one node cannot hold every
# worker.

def test_a_job_started_late_cannot_run_past_the_budget():
    async def slow():
        await asyncio.sleep(10)
        return 1

    async def main():
        b = Budget(seconds=2.0)
        s = Scheduler(b, max_workers=1, floor=0.2, slice_seconds=30.0)
        s.add(Job("n", "slow", slow))
        t0 = time.time()
        out = await s.run()
        return time.time() - t0, out

    took, out = asyncio.run(main())
    assert took < 2.7
    assert out["cut"] == 1
    assert out["gaps"] == []


def test_the_slice_is_worked_out_when_the_job_starts_not_when_it_is_queued():
    job = Job("n", "arm", None)
    fresh = Scheduler(Budget(seconds=100.0), slice_seconds=30.0)
    late = Scheduler(Budget(seconds=100.0, started_at=time.time() - 96.0), slice_seconds=30.0)
    assert fresh.slice_for(job, {"n"}) == pytest.approx(30.0, abs=0.5)
    assert late.slice_for(job, {"n"}) == pytest.approx(4.0, abs=0.5)


def test_a_crowded_queue_gives_each_node_a_share_of_the_clock():
    s = Scheduler(Budget(seconds=100.0), slice_seconds=30.0, min_slice=5.0)
    job = Job("n", "arm", None)
    assert s.slice_for(job, {"a", "b", "c", "d"}) == pytest.approx(25.0, abs=0.5)
    assert s.slice_for(job, {"a"}) == pytest.approx(30.0, abs=0.5)
    # an arm that knows what it needs keeps it, but never more than what is left
    sweep = Job("n", "maigret", None, slice=45.0)
    assert s.slice_for(sweep, {"a", "b", "c", "d"}) == pytest.approx(45.0, abs=0.5)
    assert s.slice_for(sweep, {"a"}) <= 100.0


def test_a_job_that_needs_its_slice_is_not_cut():
    async def work():
        await asyncio.sleep(1.2)
        return 3

    async def main():
        s = Scheduler(Budget(seconds=30.0), max_workers=1, slice_seconds=5.0)
        s.add(Job("n", "arm", work))
        return await s.run()

    out = asyncio.run(main())
    assert out["cut"] == 0
    assert out["arms"]["arm"]["hits"] == 3


def test_a_cut_job_does_not_sink_the_arms_measured_yield():
    async def slow():
        await asyncio.sleep(10)
        return 5

    async def main():
        s = Scheduler(Budget(seconds=2.0), max_workers=1, floor=0.2, slice_seconds=30.0)
        s.add(Job("n", "arm", slow))
        await s.run()
        return s

    s = asyncio.run(main())
    assert s.ran == {}
    assert s.yield_of("arm") == 0.5


def test_one_node_cannot_hold_every_worker():
    started = []

    async def work(name):
        started.append(name)
        await asyncio.sleep(0.35)
        return 1

    async def main():
        s = Scheduler(Budget(seconds=10.0), max_workers=2, max_per_node=1, floor=0.2)
        s.add(Job("a", "a1", lambda: work("a1"), score=0.9))
        s.add(Job("a", "a2", lambda: work("a2"), score=0.8))
        s.add(Job("b", "b1", lambda: work("b1"), score=0.1))
        await s.run()
        return started

    order = asyncio.run(main())
    assert "b1" in order
    assert order.index("b1") < order.index("a2")


# -- the graph prints -------------------------------------------------------
#
# The dossier is built from the investigation, so what the nodes proved is what the page
# says. There is no second bookkeeping object left to drift out of step with it.

def _fill(store):
    from thousand_eyes.identity.claim import Proof
    store.add("full_name", "Subject Name", Proof(
        source="github_commits", url="https://github.com/search?q=x", evidence="email_keyed"))
    store.add("account", "GitHub: seeduser", Proof(
        source="github", url="https://github.com/seeduser", evidence="profile_page"))
    store.add("account", "GitHub: seeduser", Proof(
        source="github_commits", url="https://github.com/search?q=x", evidence="email_keyed"))


def test_the_dossier_from_the_investigation_matches_the_one_from_a_ledger():
    from thousand_eyes.dossier_model import Dossier
    from thousand_eyes.identity.ledger import ProofLedger

    ledger = ProofLedger()
    _fill(ledger)
    inv = Investigation(seed="a@b.com")
    _fill(inv.claims)

    old = Dossier.from_ledger(ledger, seed_email="a@b.com")
    new = Dossier.from_investigation(inv, seed_email="a@b.com")
    assert [s.to_dict() for s in new.sections] == [s.to_dict() for s in old.sections]
    assert new.counts()["lines"] > 0


def test_an_investigation_carries_its_own_field_claims():
    from thousand_eyes.dossier_model import Dossier
    from thousand_eyes.identity.claim import Proof
    from thousand_eyes.identity.ledger import ProofLedger

    inv = Investigation(seed="a@b.com")
    assert isinstance(inv.claims, ProofLedger)
    inv.claims.add("full_name", "Subject Name", Proof(
        source="github_commits", url="https://github.com/search?q=x", evidence="email_keyed"))
    d = Dossier.from_investigation(inv, seed_email="a@b.com")
    assert any("Subject Name" in ln.text for s in d.sections for ln in s.lines)


# -- lanes ------------------------------------------------------------------
#
# Four domain lanes run in parallel, so progress and the estimate are per lane: a run is
# finished when the slowest lane is, and an estimate that averaged them would promise a
# finish that one lane cannot make.

def test_each_lane_reports_its_own_progress():
    async def work():
        await asyncio.sleep(0.02)
        return 1

    async def main():
        s = Scheduler(Budget(seconds=10.0), max_workers=4, floor=0.2)
        s.add(Job("a", "github", work, domain="social"))
        s.add(Job("a", "npm", work, domain="work"))
        s.add(Job("b", "gravatar", work, domain="biodata"))
        s.add(Job("b", "github", work, domain="social"))
        return await s.run()

    out = asyncio.run(main())
    assert out["lanes"]["social"]["done"] == 2
    assert out["lanes"]["work"]["queued"] == 1
    assert out["lanes"]["biodata"]["done"] == 1
    assert out["lanes"]["social"]["hits"] == 2


def test_the_estimate_is_the_slowest_lane_not_the_average():
    s = Scheduler(Budget(seconds=60.0))
    s.lanes = {
        "social": {"queued": 4, "done": 1, "seconds": 10.0, "hits": 0, "cut": 0},
        "work": {"queued": 2, "done": 2, "seconds": 0.4, "hits": 0, "cut": 0},
    }
    # 10s per job with three left, not the (10.4s / 3 done) * 3 the average would give
    assert s.lane_eta() == pytest.approx(30.0, abs=0.5)


def test_a_lane_that_finishes_early_does_not_hold_the_estimate_up():
    s = Scheduler(Budget(seconds=60.0))
    s.lanes = {"work": {"queued": 2, "done": 2, "seconds": 4.0, "hits": 0, "cut": 0}}
    assert s.lane_eta() == 0.0


def test_the_text_renderer_prints_the_lanes_and_the_estimate():
    from thousand_eyes.dossier_model import Dossier, render_text

    d = Dossier(seed_email="a@b.com", meta={
        "lanes": {"social": {"queued": 9, "done": 9, "seconds": 21.3, "hits": 4, "cut": 0},
                  "biodata": {"queued": 6, "done": 2, "seconds": 12.0, "hits": 1, "cut": 0}},
        "eta": 24.0, "budget": {"seconds": 90.0}})
    text = render_text(d)
    assert "lanes: social 9/9 jobs in 21.3s" in text
    assert "biodata 2/6 jobs in 12.0s" in text
    assert "24s of queued work did not fit the 90s budget" in text


def test_a_run_without_lanes_prints_no_lane_block():
    from thousand_eyes.dossier_model import Dossier, render_text

    assert "lanes:" not in render_text(Dossier(seed_email="a@b.com", meta={}))


# -- the wildfire's bounds --------------------------------------------------
#
# Depth, not a global count: the old rule stopped expanding handles after three had been
# asked about, so a fourth handle found later - a different account - was never searched.

def _node(kind="handle", depth=1, confirmed=True, expanded=False):
    from thousand_eyes.core.graph import Node
    from thousand_eyes.core.evidence import Evidence
    n = Node(kind=kind, value="x" + str(depth), depth=depth, expanded=expanded)
    if confirmed:
        n.add(kind, n.value, Evidence(source="a", url="https://one.test/x", email_keyed=True))
    return n


def test_a_handle_past_the_depth_bound_is_not_asked_about():
    from thousand_eyes.core.domains import MAX_NODE_DEPTH, may_expand
    assert may_expand(_node(depth=MAX_NODE_DEPTH), {}) is True
    assert may_expand(_node(depth=MAX_NODE_DEPTH + 1), {}) is False


def test_a_later_handle_still_expands_after_others_have():
    from thousand_eyes.core.domains import may_expand
    assert may_expand(_node(depth=3), {"handle": 3}) is True


def test_a_per_kind_cap_bounds_one_kind_and_not_the_others():
    from thousand_eyes.core.domains import EXPANSION_CAP, may_expand
    full = {"handle": EXPANSION_CAP["handle"]}
    assert may_expand(_node("handle"), full) is False
    assert may_expand(_node("name"), full) is True


def test_an_unconfirmed_handle_is_not_asked_about_but_a_name_may_be():
    from thousand_eyes.core.domains import may_expand
    assert may_expand(_node("handle", confirmed=False), {}) is False
    assert may_expand(_node("name", confirmed=False), {}) is True


# -- leads off a proved account ---------------------------------------------
#
# A profile that publishes a homepage names a domain, and one that publishes a linked
# account names a handle. Both are leads: the page proves the link exists, not that the
# account is this person's, so they carry the page as evidence and stay unconfirmed.

def test_a_profile_link_becomes_a_domain_lead_with_the_page_as_evidence():
    from thousand_eyes.core.run import link_nodes

    got = link_nodes("handle:seeduser", [
        ("history", "homepage https://www.example.dev/about", "https://github.com/seeduser"),
        ("social", "@seeduser", "https://github.com/seeduser"),
        ("full_name", "Subject Name", "https://github.com/seeduser"),
    ])
    assert got == [
        ("domain", "example.dev", "https://github.com/seeduser"),
        ("handle", "seeduser", "https://github.com/seeduser"),
    ]


def test_a_link_with_no_host_is_not_a_domain_lead():
    from thousand_eyes.core.run import link_nodes

    assert link_nodes("handle:x", [("history", "homepage mailto:someone@example.dev", "")]) == []


def test_a_lead_off_a_proved_node_may_expand_and_a_stray_one_may_not():
    from thousand_eyes.core.domains import LEAD_DISCOUNT, may_expand

    lead = _node("handle", confirmed=False)
    assert may_expand(lead, {}, parent_confirmed=True) is True
    assert may_expand(lead, {}, parent_confirmed=False) is False
    assert 0.0 < LEAD_DISCOUNT < 1.0


def test_an_arm_with_no_slice_of_its_own_gets_what_is_left_of_the_run():
    from thousand_eyes.core.run import SLICE_OF

    s = Scheduler(Budget(seconds=100.0), slice_seconds=15.0, min_slice=5.0)
    job = Job("n", "user_scanner", None, slice=SLICE_OF["user_scanner"])
    # never shared away between nodes, and never more than the clock has left
    assert s.slice_for(job, {"a", "b", "c", "d"}) == pytest.approx(100.0, abs=1.0)
    late = Scheduler(Budget(seconds=100.0, started_at=time.time() - 97.0), slice_seconds=15.0)
    assert late.slice_for(job, {"a", "b", "c", "d"}) == pytest.approx(3.0, abs=0.5)


# -- an image as identity evidence ------------------------------------------
#
# The sweeps already reach the accounts; what they lack is evidence that the account is his.
# A profile that serves an image byte-identical to one keyed to him is that evidence - and
# only an exact byte match is. A resized or re-encoded copy is the same picture to a person
# and a different hash here, which is the point: a near match prints a false line.

def test_the_one_image_a_profile_serves_is_the_og_image_first():
    from thousand_eyes.workers.verify import pick_image

    html = ('<meta property="og:image" content="//cdn.test/a.png">'
            '<img src="/b.png">')
    assert pick_image(html, "https://site.test/x") == "https://cdn.test/a.png"
    assert pick_image('<img src="/b.png">', "https://site.test/x") == "https://site.test/b.png"
    assert pick_image("<html></html>") == ""


def test_only_an_exact_byte_match_is_an_artifact_match():
    from thousand_eyes.workers.verify import artifact_match

    keyed = {"abc123": {"kind": "gravatar", "for": "a@b.com"}}
    assert artifact_match("abc123", keyed)["kind"] == "gravatar"
    assert artifact_match("abc124", keyed) == {}      # one byte different: not a match
    assert artifact_match("", keyed) == {}


def _ctx_with_ledger():
    from thousand_eyes.identity.graph import LeadGraph
    from thousand_eyes.identity.ledger import ProofLedger
    from thousand_eyes.workers.base import WorkerContext
    import time
    led = ProofLedger()
    ctx = WorkerContext(client=None, ledger=led, graph=LeadGraph(),
                        deadline=time.time() + 10, emit=lambda *a, **k: None)
    return ctx, led


def _candidate(kind):
    from thousand_eyes.models import Finding
    return Finding(kind="account", source="wmn", title="TikTok: seeduser",
                   url="https://www.tiktok.com/@seeduser", snippet="", tier=2,
                   data={"platform": "TikTok", "value": "seeduser",
                         "verified_title": "seeduser",
                         "avatar_match": {"kind": kind, "for": "seeduser",
                                          "sha256": "abc123", "image_url": "https://x.test/i.png"}})


def test_a_gravatar_match_confirms_on_its_own_and_an_inherited_one_does_not():
    from thousand_eyes.workers.mapping import ingest

    ctx, led = _ctx_with_ledger()
    ingest(ctx, "seeduser", "wmn", type("R", (), {"findings": [_candidate("gravatar")]})(),
           seed_type="handle")
    grav = [c for c in led.claims("social") + led.claims("account") if "TikTok" in c.value]
    assert grav and grav[0].proved is True          # address-keyed: one source is enough
    assert grav[0].confidence >= 0.6

    ctx2, led2 = _ctx_with_ledger()
    ingest(ctx2, "seeduser", "wmn", type("R", (), {"findings": [_candidate("handle")]})(),
           seed_type="handle")
    inh = [c for c in led2.claims("social") + led2.claims("account") if "TikTok" in c.value]
    assert inh and inh[0].proved is False           # inherited: one source is not enough
    assert inh[0].n_sources == 1


# -- a cancelled sweep takes its child with it ------------------------------
#
# The scheduler stops a job at its slice. CancelledError is not an Exception, so nothing
# used to kill the subprocess the arm started: measured, a user-scanner sweep was still
# running after the dossier had printed and the process had exited.

def _stub_sweep(tmp_path, seconds=30):
    pidfile = tmp_path / "pid"
    stub = tmp_path / "stub-scanner"
    stub.write_text("#!/bin/sh\necho $$ > %s\nsleep %d\n" % (pidfile, seconds))
    stub.chmod(0o755)
    return stub, pidfile


def _alive(pid):
    import os
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_a_cancelled_sweep_takes_its_child_process_with_it(tmp_path):
    import os
    from thousand_eyes.modules import tools_arm

    stub, pidfile = _stub_sweep(tmp_path)

    async def main():
        task = asyncio.create_task(tools_arm._run_tool(str(stub), "a@b.com", 30.0))
        for _ in range(50):
            await asyncio.sleep(0.02)
            if pidfile.exists() and pidfile.read_text().strip():
                break
        pid = int(pidfile.read_text().strip())
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        await asyncio.sleep(0.2)
        return pid

    pid = asyncio.run(main())
    assert _alive(pid) is False


def test_a_sweep_that_runs_out_of_time_takes_its_child_with_it(tmp_path):
    from thousand_eyes.modules import tools_arm

    stub, pidfile = _stub_sweep(tmp_path, seconds=30)

    async def main():
        out = await tools_arm._run_tool(str(stub), "a@b.com", 0.4)
        pid = int(pidfile.read_text().strip())
        await asyncio.sleep(0.2)
        return out, pid

    out, pid = asyncio.run(main())
    assert out == (None, "timeout")
    assert _alive(pid) is False


def test_cancelled_jobs_finish_cleaning_up_before_the_run_returns():
    """A cancelled sweep used to unwind after the dossier was printed: measured, a run that
    reported 52s kept the process alive another 28 while a killed sweep closed its pool."""
    state = {"cleaned": False}

    async def slow():
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            await asyncio.sleep(0.2)          # cleanup that takes real time
            state["cleaned"] = True
            raise

    async def main():
        s = Scheduler(Budget(seconds=1.0), max_workers=1, floor=0.2, slice_seconds=30.0)
        s.add(Job("n", "slow", slow))
        await s.run()
        return state["cleaned"]

    assert asyncio.run(main()) is True


def test_the_cli_leaves_without_waiting_for_abandoned_lookups(monkeypatch):
    """asyncio.run() waits for the default executor; a stopped sweep leaves DNS lookups in
    it. Measured: dossier at 82.5s, process gone at 96-100s, all of it after the results."""
    from thousand_eyes import cli

    seen = {}

    class _Stop(Exception):
        pass

    def fake_exit(code):
        seen["code"] = code
        raise _Stop()

    monkeypatch.setattr(cli.os, "_exit", fake_exit)

    async def work():
        return 7

    with pytest.raises(_Stop):
        cli._run_and_exit(work())
    assert seen["code"] == 7


def test_the_interface_hook_survives_the_engines_progress_calls():
    """The engine reports progress as (arm, state, node); the interface's hook takes none.
    Found by running the interface's own path: it raised TypeError on the first job."""
    from thousand_eyes.tui.runner import _call_with_progress

    seen = []

    async def fn(email, on_progress=None, budget=None):
        on_progress("arm", "start", "node")
        return ("ok", email, budget)

    got = asyncio.run(_call_with_progress(fn, "a@b.com", lambda: seen.append(1), 120.0))
    assert got == ("ok", "a@b.com", 120.0)
    assert seen == [1]


def test_the_scheduler_reports_each_job_finishing():
    """The interface counts jobs done from these events; without a finish event it sat at
    0% for the whole run, because only the classic engine ever reported completions."""
    events = []

    async def work():
        return 2

    async def main():
        s = Scheduler(Budget(seconds=5.0), max_workers=1, floor=0.2,
                      on_progress=lambda arm, state, node: events.append((arm, state)))
        s.add(Job("n", "arm", work))
        await s.run()

    asyncio.run(main())
    assert ("arm", "start") in events
    assert ("arm", "done") in events


# -- an archived profile is a date the person cannot edit -------------------

def test_the_earliest_capture_wins_and_the_header_is_not_a_capture():
    from thousand_eyes.modules.wayback_profile import first_capture

    rows = [["timestamp", "original"],
            ["20140804021806", "https://github.com/x"],
            ["20130718044710", "https://github.com/x"],
            ["not-a-date", "https://github.com/x"]]
    assert first_capture(rows) == ("20130718044710", "https://github.com/x")
    assert first_capture([]) == ("", "")


def test_a_capture_becomes_a_date_and_a_snapshot_url_a_reader_can_open():
    from thousand_eyes.modules.wayback_profile import as_date, snapshot_url

    assert as_date("20130718044710") == "2013-07-18"
    assert snapshot_url("20130718044710", "https://github.com/x") == \
        "https://web.archive.org/web/20130718044710/https://github.com/x"


class _Resp:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status

    def json(self):
        return self._payload


class _Client:
    def __init__(self, payload):
        self.payload = payload

    async def get(self, url, params=None, timeout=None):
        return _Resp(self.payload)


def test_an_archived_profile_prints_a_history_line_and_an_unarchived_one_prints_nothing():
    from thousand_eyes.modules.wayback_profile import history
    from thousand_eyes.workers.mapping import ingest

    rows = [["timestamp", "original"], ["20130718044710", "https://github.com/seeduser"]]
    ctx, led = _ctx_with_ledger()
    res = asyncio.run(history(_Client(rows), "https://github.com/seeduser"))
    ingest(ctx, "seeduser", "wayback", res, seed_type="email")
    hist = [c for c in led.claims("history") if "archived" in c.value]
    assert hist and hist[0].proved is True          # the profile is tied to the address
    assert hist[0].urls()[0].startswith("https://web.archive.org/web/")

    ctx2, led2 = _ctx_with_ledger()
    empty = asyncio.run(history(_Client([]), "https://github.com/nobody"))
    ingest(ctx2, "nobody", "wayback", empty, seed_type="email")
    assert [c for c in led2.claims("history") if "archived" in c.value] == []
    assert empty.checked == 1                        # answered, and the answer is nothing
