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


def test_the_cli_offers_the_new_engine_and_keeps_the_old_one():
    from thousand_eyes.cli import build_parser
    a = build_parser().parse_args(["someone@example.com", "--engine", "v2"])
    assert a.engine == "v2"
    assert build_parser().parse_args(["someone@example.com"]).engine == "classic"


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
