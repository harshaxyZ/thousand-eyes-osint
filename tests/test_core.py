import pytest

from thousand_eyes.engine import Engine, ghost_email, ghost_handle
from thousand_eyes.models import Finding, ModuleResult, truth_score
from thousand_eyes.registry import MODULES, SEED_TYPES


def test_registry_loads_and_every_module_is_callable():
    assert len(MODULES) >= 25
    for spec in MODULES:
        assert callable(spec.fn), spec.name
        assert spec.seeds, spec.name
        for s in spec.seeds:
            assert s in SEED_TYPES, (spec.name, s)


def test_ghost_identities_cannot_exist():
    e = ghost_email()
    assert e.endswith(".invalid") and "ghost-" in e
    assert ghost_handle().startswith("gh-")
    assert ghost_email() != ghost_email()


def test_ghost_subtraction_drops_what_the_control_finds():
    eng = Engine(ghost=True)
    real = [
        Finding(kind="account", source="x", title="github-bob", url="u1", snippet="login=bob"),
        Finding(kind="account", source="x", title="fake-site", url="u2", snippet=""),
    ]
    kept = eng._filter_ghost(real, {"fake-site", "u2"}, "bob")
    assert len(kept) == 1 and kept[0].title == "github-bob"


def test_templated_urls_without_snippet_are_dropped():
    eng = Engine()
    f = [Finding(kind="account", source="gosearch", title="pepper", url="u/bob@y/", snippet="")]
    assert eng._filter_ghost(f, set(), "bob@y") == []


def test_truth_score_combines_independent_evidence():
    one = truth_score(["handle_only"])
    two = truth_score(["handle_only", "pHash"])
    three = truth_score(["handle_only", "pHash", "bio_link"])
    assert one < two < three
    assert truth_score([]) == 0.0
    assert truth_score(["body_named"]) > 0.9


def test_dedupe_keeps_highest_confidence():
    eng = Engine()
    a = Finding(kind="account", source="s", title="x", url="u", confidence=0.4)
    b = Finding(kind="account", source="s", title="x", url="u", confidence=0.9)
    out = eng._dedupe([a, b])
    assert len(out) == 1 and out[0].confidence == 0.9


@pytest.mark.asyncio
async def test_engine_survives_a_module_that_raises():
    async def boom(client, seed):
        raise RuntimeError("network exploded")

    from thousand_eyes.registry import ModuleSpec
    import thousand_eyes.engine as E
    original = E.MODULES
    E.MODULES = [ModuleSpec("boom", ("email",), boom, "signal")]
    try:
        res = await Engine(quiet=True, ghost=False).run("nobody", "email")
    finally:
        E.MODULES = original
    assert res.findings == []
    assert any("network exploded" in why for _, why in res.failures)


@pytest.mark.asyncio
async def test_every_module_returns_the_contract_shape():
    from thousand_eyes.http import Client
    async with Client(timeout=1.0) as c:
        for spec in MODULES:
            res = await spec.fn(c, "nobody")
            assert isinstance(res, ModuleResult), spec.name
            assert res.error is None or isinstance(res.error, str), spec.name
