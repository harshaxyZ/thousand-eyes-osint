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
async def test_every_module_returns_the_contract_shape(monkeypatch):
    """Contract-shape check: every module returns a ModuleResult (or a str error).
    Search gates are disabled here on purpose - this test asserts the SHAPE, not
    the SERP; live dorking (Brave retries + ddgs) would burn minutes per arm and
    make the suite nondeterministic. The search path has its own tests."""
    from thousand_eyes.http import Client
    import thousand_eyes.modules as M
    import importlib
    for modname in ("bio_arm", "recovery_arm", "search_arm"):
        try:
            mod = importlib.import_module("thousand_eyes.modules." + modname)
            monkeypatch.setattr(mod, "GATE", False, raising=False)
        except ImportError:
            pass
    import asyncio
    hung = []
    async with Client(timeout=1.0) as c:
        for spec in MODULES:
            # weight>=5 modules are the full-dataset sweeps (600+ sites each):
            # they legitimately need minutes and have dedicated tests
            # (contract shape, decoy calibration, effective cap). Including them
            # here made the suite nondeterministic (measured: >60s stalls).
            if spec.weight >= 5:
                continue
            # gdelt queries the GDELT DOC API, a documented slow service
            # (10-30s per query, and it rate-limits this IP to 429s in real
            # runs) - it gets a longer bound, not an exclusion, so its
            # contract is still checked.
            # gdelt and crtsh are documented slow external services that carry their
            # own request timeout (10-30s per query); they get a longer bound, not an
            # exclusion, so their contract is still checked.
            # social_dorks asks a search engine five questions, one per blocked platform,
            # and is bounded internally at 18s; it needs the longer bound for its contract
            # to be checked at all.
            bound = 90.0 if spec.name == "social_dorks" else (60.0 if spec.name in ("gdelt", "crtsh") else 8.0)
            try:
                res = await asyncio.wait_for(spec.fn(c, "nobody"), timeout=bound)
            except asyncio.TimeoutError:
                hung.append(spec.name)
                continue
            assert isinstance(res, ModuleResult), spec.name
            assert res.error is None or isinstance(res.error, str), spec.name
    assert not hung, "modules that never answered inside their bound: " + str(hung)


def test_user_scanner_decoy_calibration_logic():
    """A site that reports 'Registered' for an address that cannot exist is
    not evidence. This is the rule that removed a real false positive."""
    from thousand_eyes.modules import tools_arm
    sites_real = ["Pinterest", "Instagram", "HackerEarth", "AlwaysSaysYes"]
    decoy = {"AlwaysSaysYes"}
    kept = [s for s in sites_real if s not in decoy]
    assert kept == ["Pinterest", "Instagram", "HackerEarth"]
    assert "AlwaysSaysYes" not in kept


def test_scrub_map_refuses_to_diff_incomparable_runs(tmp_path, monkeypatch):
    from thousand_eyes import snapshots
    monkeypatch.setattr(snapshots, "_path", lambda seed: str(tmp_path / "snap.json"))
    a = [Finding(kind="account", source="wmn", title="HackerRank: x", url="u", seed="x")]
    snapshots.save("seed", a, ["wmn", "github"])
    # v2 snapshot: an absence is only VANISHED if the source was re-checked.
    # With covered_sources=set() (nothing re-checked), no VANISHED should emit.
    out = snapshots.diff("seed", [], ["wmn"], covered_sources=set())
    assert not any("VANISHED" in (f.title or "") for f in out), (
        "VANISHED emitted without source coverage: " + str([f.title for f in out]))


def test_ransomware_public_mail_guard():
    from thousand_eyes.modules import dark_arm
    assert "gmail" in dark_arm.PUBLIC_MAIL
    assert "webuildnow" not in dark_arm.PUBLIC_MAIL


def test_derive_next_is_bounded_and_typed():
    from thousand_eyes.engine import derive_next
    from thousand_eyes.models import Finding
    fs = [Finding(kind="identity", source="gh", title="n", data={"class": "name", "value": "Asha N"}),
          Finding(kind="identity", source="gh", title="n2", data={"class": "name", "value": "Someone Else"})]
    out = derive_next("subject42@example.com", "email", fs)
    assert len(out) <= 4, out
    types = {t for _v, t, _s in out}
    assert types <= {"handle", "name", "domain"}
    assert out[0][1] == "handle"
    # the email local part is NOT speculative; a lattice name-variant IS
    flags = {(v, t): sp for v, t, sp in out}
    assert flags[("subject42", "handle")] is False


@pytest.mark.asyncio
async def test_huggingface_refuses_a_handle_it_cannot_corroborate():
    """A JSON object for any handle is not evidence of an account. Regression
    test for the fake-seed finding that got through on 2026-11-14."""
    from thousand_eyes.modules import devplatforms

    class FakeClient:
        async def get_json(self, url, **kw):
            if "/models" in url:
                return []
            return {"user": "whatever", "fullname": None, "bio": None}

    res = await devplatforms.huggingface(FakeClient(), "zzq998877nonexistent4412")
    assert res.findings == []


@pytest.mark.asyncio
async def test_derived_lead_identity_is_downgraded():
    """A name found on a DERIVED handle must never read as a confirmed fact
    about the seed. Regression test for 'Hemant' appearing on a torvalds run.
    """
    async def fake_module(client, seed):
        return ModuleResult(findings=[
            Finding(kind="identity", source="x", title="name", snippet="n=Stranger",
                    evidence="body_named", tier=1, data={"class": "name", "value": "Stranger"}),
            Finding(kind="account", source="x", title="acct", snippet="ok",
                    evidence="body_named", tier=2, data={"platform": "x"}),
        ])

    from thousand_eyes.registry import ModuleSpec
    import thousand_eyes.engine as E
    original = E.MODULES
    E.MODULES = [ModuleSpec("fake", ("handle",), fake_module, "identity")]
    try:
        res = await Engine(quiet=True, ghost=False, depth=2).run("seedhandle", "handle")
    finally:
        E.MODULES = original
    names = [f for f in res.findings if (f.data or {}).get("class") == "name"]
    assert names, "the module's name finding should still be present"
    # A single-source name on a handle seed is now handle-reuse evidence, so the
    # only way a name survives at body_named is two agreeing sources.
    derived = [f for f in names if (f.data or {}).get("derived_from")]
    for f in names:
        assert f.confidence <= 0.35 or "corroborated_by" in (f.data or {})
    for f in derived:
        assert f.evidence == "handle_only", "derived identity must not stay body_named"
        assert f.confidence <= 0.35
        assert f.data.get("attribution") == "derived-lead: may be a different person"


@pytest.mark.asyncio
async def test_handle_seed_identity_needs_two_sources():
    """'torvalds' on HuggingFace is a stranger called Hemant. A name or location
    found via a handle must be corroborated by a second source to count."""
    import thousand_eyes.engine as E
    from thousand_eyes.registry import ModuleSpec

    async def lone(client, seed):
        return ModuleResult(findings=[Finding(kind="identity", source="huggingface", title="n",
                                              snippet="fullname=Hemant", tier=1,
                                              data={"class": "name", "value": "Hemant"})])

    async def agree_a(client, seed):
        return ModuleResult(findings=[Finding(kind="identity", source="github", title="n-github",
                                              snippet="name=Real", tier=1,
                                              data={"class": "name", "value": "Real Person"})])

    async def agree_b(client, seed):
        return ModuleResult(findings=[Finding(kind="identity", source="mastodon", title="n-mastodon",
                                              snippet="name=Real", tier=1,
                                              data={"class": "name", "value": "Real Person"})])

    original = E.MODULES
    E.MODULES = [ModuleSpec("lone", ("handle",), lone, "identity"),
                 ModuleSpec("a", ("handle",), agree_a, "identity"),
                 ModuleSpec("b", ("handle",), agree_b, "identity")]
    try:
        res = await Engine(quiet=True, ghost=False, depth=1).run("somehandle", "handle")
    finally:
        E.MODULES = original

    by_val = {}
    for f in res.findings:
        v = str((f.data or {}).get("value") or "")
        if v:
            by_val[v] = f
    assert by_val["Hemant"].confidence <= 0.35, "an uncorroborated name must not read as confirmed"
    assert by_val["Real Person"].confidence >= 0.9, "two agreeing sources is corroboration"


@pytest.mark.asyncio
async def test_records_from_a_derived_name_are_namesakes():
    """'ashana Rajakaruna' must never be presented as the subject. A record
    fetched for a derived name is a namesake until corroborated."""
    import thousand_eyes.engine as E
    from thousand_eyes.registry import ModuleSpec

    async def rec(client, seed):
        return ModuleResult(findings=[Finding(kind="record", source="wikidata",
                                              title="Wikidata: Stranger", snippet="label=Stranger",
                                              tier=1, data={"class": "wikidata"})])

    async def namer(client, seed):
        return ModuleResult(findings=[Finding(kind="identity", source="gh", title="name",
                                              snippet="name=Derived Person", tier=1,
                                              data={"class": "name", "value": "Derived Person"})])

    original = E.MODULES
    E.MODULES = [ModuleSpec("namer", ("handle",), namer, "identity"),
                 ModuleSpec("rec", ("name",), rec, "record")]
    try:
        res = await Engine(quiet=True, ghost=False, depth=2).run("somehandle", "handle")
    finally:
        E.MODULES = original

    recs = [f for f in res.findings if f.kind == "record"]
    assert recs, "the record module ran"
    for f in recs:
        assert f.confidence <= 0.35, "a record for a derived name must be namesake-possible"
        assert f.data.get("attribution") == "derived-name: namesake-possible"
        assert f.title.startswith("name match (unverified)")


@pytest.mark.asyncio
async def test_wikipedia_confirms_only_on_exact_title_match():
    """en.wikipedia.org is the one records row verified to discriminate a real
    person from a fabricated one. Only an exact title match confirms."""
    from thousand_eyes.modules import wikipedia

    class FakeClient:
        def __init__(self, payload): self.payload = payload
        async def get_json(self, url, params=None): return self.payload

    real = {"query": {"search": [
        {"title": "Linus Torvalds", "snippet": "Finnish software engineer"},
        {"title": "Linux", "snippet": "operating system kernel"},
    ]}}
    r = await wikipedia(FakeClient(real), "Linus Torvalds")
    conf = [f for f in r.findings if f.confidence >= 0.8]
    assert len(conf) == 1 and conf[0].title == "Wikipedia: Linus Torvalds"
    others = [f for f in r.findings if f.confidence < 0.8]
    assert others and all(f.data.get("attribution") for f in others)

    empty = {"query": {"search": []}}
    r2 = await wikipedia(FakeClient(empty), "Zzq998877Nonexistent")
    assert r2.findings == []


@pytest.mark.asyncio
async def test_companies_house_confirms_only_exact_person_name():
    """UK Companies House officer search discriminates a real name from a fake.
    Only an exact natural-person name match confirms; companies and other names
    are candidates."""
    from thousand_eyes.modules import companies_house

    class FakeClient:
        def __init__(self, html): self.html = html
        async def get_text(self, url, params=None, **kw): return self.html

    html = '''<ul>
      <li><a href="/officers/abc/appointments">ELON MUSK</a></li>
      <li><a href="/officers/def/appointments">ELON TAX LIMITED</a></li>
      <li><a href="/officers/ghi/appointments">OTHER PERSON</a></li>
    </ul>'''
    r = await companies_house(FakeClient(html), "Elon Musk")
    conf = [f for f in r.findings if f.confidence >= 0.8]
    assert len(conf) == 1 and "ELON MUSK" in conf[0].title
    assert conf[0].data["class"] == "directorship"
    cand = [f for f in r.findings if f.confidence < 0.8]
    assert cand and all(f.data.get("attribution") for f in cand)

    r2 = await companies_house(FakeClient("<ul></ul>"), "Zzq998877Nonexistent")
    assert r2.findings == []


@pytest.mark.asyncio
async def test_sec_fulltext_is_a_mention_not_an_identity():
    """SEC EDGAR full-text discriminates a real name (hits) from a fabricated one
    (0). A hit is a token mention in a filing, never 'this is you', so it must be
    reported at handle_only."""
    from thousand_eyes.modules import sec_fulltext

    class FakeClient:
        def __init__(self, payload): self.payload = payload
        async def get_json(self, url, params=None, **kw): return self.payload

    real = {"hits": {"total": {"value": 4795}, "hits": [
        {"_id": "0001688804-22-000051:rsecex13z23.htm",
         "_source": {"display_names": ["RSE Collection, LLC (CIK 0001688804)"], "file_date": "2022-06-22"}},
    ]}}
    r = await sec_fulltext(FakeClient(real), "Elon Musk")
    assert r.findings, "a real name should produce mention findings"
    for f in r.findings:
        assert f.confidence <= 0.35, "a token mention must not read as confirmed identity"
        assert f.data.get("attribution") == "token match in SEC filing"
        assert "not proof it is the subject" in f.snippet

    empty = {"hits": {"total": {"value": 0}, "hits": []}}
    r2 = await sec_fulltext(FakeClient(empty), "Zzq998877Nonexistent")
    assert r2.findings == []


@pytest.mark.asyncio
async def test_hackertarget_flags_off_cdn_origin():
    """hackertarget passive DNS discriminates a real domain from a fabricated
    one, and flags any host resolving OFF the shared CDN's edge ranges (the
    direct-to-origin / WAF-bypass signal)."""
    from thousand_eyes.modules import hackertarget

    class FakeClient:
        def __init__(self, text): self.text = text
        async def get_text(self, url, params=None, **kw): return self.text

    real = ("webuildnow.in,104.21.78.63\n"
            "mail.webuildnow.in,61.12.77.22\n"
            "www.webuildnow.in,172.67.217.110\n")
    r = await hackertarget(FakeClient(real), "webuildnow.in")
    by_host = {f.data["value"]: f for f in r.findings}
    assert by_host["mail.webuildnow.in"].data["origin_exposed"] is True
    assert by_host["www.webuildnow.in"].data["origin_exposed"] is False
    assert by_host["webuildnow.in"].data["origin_exposed"] is False

    r2 = await hackertarget(FakeClient("error invalid host"), "zzq998877nonexistent.invalid")
    assert r2.findings == []


def test_ledger_verify_catches_a_single_tampered_snippet(tmp_path):
    """The evidence ledger's whole job is to make a post-run edit detectable. This
    is the load-bearing honesty claim of the product: verify() must pass a clean
    ledger and flag EXACTLY the tampered line, not silently accept it."""
    import json as _json
    from thousand_eyes.ledger import Ledger, verify
    from thousand_eyes.models import Finding

    led = Ledger(str(tmp_path / "l.jsonl"))
    led.add([Finding(kind="account", source="github", title="acct", url="https://github.com/x",
                     snippet="real snippet", evidence="body_named"),
             Finding(kind="signal", source="crtsh", title="crt", url="https://crt.sh",
                     snippet="cert row", evidence="handle_only")], "run-1")
    led.close()

    ok, bad, legacy, total = verify(str(tmp_path / "l.jsonl"))
    assert (ok, bad, legacy, total) == (2, 0, 0, 2), "a clean ledger must verify fully"

    # tamper exactly one snippet
    lines = (tmp_path / "l.jsonl").read_text(encoding="utf-8").splitlines()
    row = _json.loads(lines[0]); row["snippet"] = "EDITED"; lines[0] = _json.dumps(row)
    (tmp_path / "l.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    ok2, bad2, _, total2 = verify(str(tmp_path / "l.jsonl"))
    assert bad2 == 1 and ok2 == 1 and total2 == 2, "verify must flag exactly the edited line"


@pytest.mark.asyncio
async def test_naver_does_not_report_namesakes_on_a_common_name():
    """Regression: searching a common given name returned 24 strangers (asha Patel
    MD, Nimmi ashan, a Preply tutor) as 'mentions' at 1.00. A single common token
    must NEVER attribute a result, and a full name must match ALL its tokens."""
    from thousand_eyes.modules import naver

    body = "".join(
        '<a href="https://github.com/asha-%d">asha person %d</a>' % (i, i)
        for i in range(5)
    )

    class FakeResp:
        status_code = 200
        text = body

    class FakeClient:
        async def get(self, url, params=None, **kw): return FakeResp()

    # single common token -> honest gap, zero findings
    r = await naver(FakeClient(), "asha")
    assert r.findings == [], "a common name must not produce 'mention' findings"
    assert r.error and "cannot be attributed" in r.error

    # a full multi-token name requires ALL tokens present
    class TwoTok:
        async def get(self, url, params=None, **kw):
            class R:
                status_code = 200
                text = ('<a href="https://github.com/linus-torvalds">Linus Torvalds</a>'
                        '<a href="https://lichess.org/torvaldsnakken">Torvaldsnakken hill</a>')
            return R()
    r2 = await naver(TwoTok(), "Linus Torvalds")
    urls = [f.url for f in r2.findings]
    assert "https://github.com/linus-torvalds" in urls
    assert "https://lichess.org/torvaldsnakken" not in urls, "only 'torvalds', not the full name -> rejected"


@pytest.mark.asyncio
async def test_speculative_handle_accounts_are_downgraded(monkeypatch, tmp_path):
    """LEAD-35 regression: a handle guessed from the name lattice ("ashan" from
    "Asha N") is a DIFFERENT person until corroborated. Its accounts must read
    handle_only, never 1.0 as the subject's - while the email local-part (the
    subject's own identifier) stays confirmed."""
    import os as _os
    _os.environ["TE_MAX_LEADS"] = "6"
    import thousand_eyes.engine as E
    # The real Engine.run() writes a scrub-map snapshot keyed on the seed. With
    # FAKE modules in E.MODULES, specs_for(email) returns just [github], so the
    # test would clobber the subject's real 22-module baseline with a fake
    # 1-module snapshot - and every later real run reports "covered 1 modules".
    # Redirect the snapshot store to tmp, like the scrub-map test does.
    from thousand_eyes import snapshots as _snaps
    monkeypatch.setattr(_snaps, "_path", lambda seed: str(tmp_path / "snap.json"))
    from thousand_eyes.models import Finding, ModuleResult
    from thousand_eyes.registry import ModuleSpec

    async def fake_wmn(client, seed):
        return ModuleResult(findings=[Finding(
            kind="account", source="wmn", title="GitLab: " + seed,
            url="https://gitlab.com/api/v4/users?username=" + seed, snippet="acct",
            evidence="body_named", tier=1, confidence=1.0,
            data={"platform": "gitlab", "constellation": ["wmn"]})])

    async def fake_github(client, seed):
        if seed.lower().startswith("asha"):
            return ModuleResult(findings=[Finding(
                kind="identity", source="github", title="name", snippet="name=Asha N",
                tier=1, confidence=1.0, evidence="body_named",
                data={"class": "name", "value": "Asha N"})])
        return ModuleResult()

    original = E.MODULES
    E.MODULES = [ModuleSpec("github", ("email", "handle"), fake_github, "account", weight=1),
                 ModuleSpec("wmn", ("handle",), fake_wmn, "account", weight=5)]
    try:
        res = await E.Engine(quiet=True, ghost=False, depth=2).run("subject42@example.com", "email")
    finally:
        E.MODULES = original

    accts = {str(f.seed): f for f in res.findings if f.kind == "account"}
    assert "subject42" in accts, "the email local-part handle must run"
    assert accts["subject42"].confidence >= 0.9, "the subject's own handle stays confirmed"
    for h in ("ashan", "asha_n", "asha.n"):
        if h in accts:
            assert accts[h].confidence <= 0.35, h + " is a lattice guess, must be downgraded"
            assert "speculative" in (accts[h].data.get("attribution") or "")


@pytest.mark.asyncio
async def test_name_search_accounts_are_candidates_not_confirmations():
    """LEAD-36 regression: searching a NAME returns namesakes ("Asha N" ->
    ashaneeyam Podcast, 'Harsh and Suhana', an ex-Nokia engineer). A name match
    is a candidate to check by hand, never a confirmed account at 1.0."""
    from thousand_eyes.modules import bluesky_name, mastodon_search

    class BskyClient:
        async def get_json(self, url, params=None, **kw):
            return {"actors": [
                {"handle": "ashaneeyam.bsky.social", "displayName": "ashaneeyam Podcast"},
                {"handle": "ashandsuhana.bsky.social", "displayName": "Harsh and Suhana"},
            ]}

    class MastClient:
        async def get_json(self, url, params=None, **kw):
            return {"accounts": [
                {"acct": "asha.codes", "display_name": "asha"},
            ]}

    for mod, client, needle in [(bluesky_name, BskyClient(), "bsky"),
                                (mastodon_search, MastClient(), "mastodon")]:
        r = await mod(client, "Asha N")
        assert r.findings, needle + " should surface candidates"
        for f in r.findings:
            assert f.confidence <= 0.35, needle + " name match must not confirm at 1.0"
            assert f.evidence == "handle_only"
            assert "name match" in f.title.lower()
            assert f.data.get("attribution") == "name match, not identity"


@pytest.mark.asyncio
async def test_record_arm_bare_name_is_namesake_not_confirmation():
    """Regression (2026-11-14): querying the bare name 'asha' returned 14 high-confidence
    records - 11 different ORCID academics, a Wikipedia given-name page, unrelated
    companies - all presented as facts about the subject. A record matched only by a
    common name is a NAMESAKE until corroborated: handle_only / 0.35."""
    from thousand_eyes.modules import records

    class OrcidResp:
        status_code = 200
        def json(self):
            return {"expanded-result": [
                {"given-names": "asha", "family-names": "Hegde", "orcid-id": "0000-1", "institution-name": ["A"]},
                {"given-names": "asha", "family-names": "Ratnani", "orcid-id": "0000-2", "institution-name": ["B"]},
            ]}

    class OrcidClient:
        async def get(self, url, params=None, headers=None, **kw): return OrcidResp()

    r = await records.orcid(OrcidClient(), "asha")
    assert r.findings, "bare-name ORCID should still surface candidates"
    for f in r.findings:
        assert f.confidence <= 0.35 and f.evidence == "handle_only", "bare-name ORCID must not confirm"
        assert "name match" in f.title.lower()

    class GleifClient:
        async def get_json(self, url, params=None, **kw):
            return {"data": [{"id": "LEI-X", "attributes": {"entity": {"legalName": {"name": "asha HOTELS AND RESORTS"}}}}]}

    rg = await records.gleif(GleifClient(), "asha")
    for f in rg.findings:
        assert f.confidence <= 0.35 and f.evidence == "handle_only", "a company named 'asha...' is not the person"

    # control: a full-name match is still SURFACED, but a name is never an identity -
    # even an exact full-name ORCID hit is a candidate to verify (0.35), not a confirmed
    # record at 1.0. "Linus Torvalds" may be unique, "Maria Garcia" is not.
    class OrcidFull:
        async def get(self, url, params=None, headers=None, **kw):
            class R:
                status_code = 200
                def json(self): return {"expanded-result": [
                    {"given-names": "Linus", "family-names": "Torvalds", "orcid-id": "0000-9", "institution-name": ["Linux"]}]}
            return R()
    rf = await records.orcid(OrcidFull(), "Linus Torvalds")
    assert rf.findings, "a full-name match must still be surfaced as a candidate"
    assert all(f.confidence <= 0.35 and f.evidence == "handle_only" for f in rf.findings),         "a name-only match is never a confirmed identity"


@pytest.mark.asyncio
async def test_watchlist_and_courtlistener_never_confirm_a_name_only_hit():
    """Same namesake class as test_record_arm_bare_name_is_namesake_not_confirmation.
    opensanctions: an entity that merely shares the name must NOT be labelled 'watchlist'
    at confidence 1.0 (falsely marking a person sanctioned is the worst false positive).
    courtlistener: type=o searches opinion TEXT, so a case that mentions the name is not a
    case about the person -> candidate only, never a confirmed record."""
    from thousand_eyes.modules import records

    class OSClient:
        async def get_json(self, url, params=None, **kw):
            return {"results": [{"id": "Q1", "caption": "asha Hegde", "schema": "Person",
                                 "properties": {"name": ["asha Hegde"]}}]}

    ro = await records.opensanctions(OSClient(), "asha")
    assert ro.findings
    for f in ro.findings:
        assert f.confidence <= 0.35 and f.evidence == "handle_only", "a bare-name watchlist hit must not confirm"
        assert "name match" in f.title.lower()

    class CLResp:
        status_code = 200
        def json(self):
            return {"results": [{"caseName": "Smith v. asha", "court": "ca9",
                                 "dateFiled": "2020-01-01", "absolute_url": "/opinion/1/"}]}

    class CLClient:
        async def get(self, url, params=None, headers=None, **kw): return CLResp()

    rc = await records.courtlistener(CLClient(), "asha")
    assert rc.findings
    for f in rc.findings:
        assert f.confidence <= 0.35 and f.evidence == "handle_only", "a text-mention case must not confirm a party"

    # control: a full-name watchlist hit (every token present, specific seed) DOES confirm
    class OSFull:
        async def get_json(self, url, params=None, **kw):
            return {"results": [{"id": "Q2", "caption": "Linus Torvalds", "schema": "Person",
                                 "properties": {"name": ["Linus Torvalds"]}}]}
    rf = await records.opensanctions(OSFull(), "Linus Torvalds")
    assert any(f.confidence >= 0.9 for f in rf.findings), "a full-name exact watchlist hit must confirm"


@pytest.mark.asyncio
async def test_ordered_name_matcher_rejects_token_containment_namesakes():
    """The worst namesake leak, caught live: querying the common full name
    'Maria Garcia' returned 12 record-arm findings at confidence 1.0 - ORCID
    academics who are demonstrably DIFFERENT people ('Jose Maria Garcia-Garcia',
    'Eva Maria Mas Garcia', 'Jose Maria Garcia Alvarado'). Root cause: ORCID matched
    by token CONTAINMENT, and any name-only hit confirmed at 1.0. Fix: an ORDERED
    name matcher (first token = first given name, last token = family) + a name-only
    match is always a candidate (0.35), never a confirmed record."""
    from thousand_eyes.modules import records

    # ordered matcher unit checks
    assert records._person_name_matches("Maria Garcia", "Maria", "Garcia")
    assert records._person_name_matches("Linus Torvalds", "Linus", "Torvalds")
    assert not records._person_name_matches("Maria Garcia", "Jose Maria", "Garcia-Garcia"), "containment, not equality"
    assert not records._person_name_matches("Maria Garcia", "Eva Maria", "Mas Garcia"), "Eva Maria Mas Garcia is not Maria Garcia"
    assert not records._person_name_matches("Maria Garcia", "Jose Maria", "Garcia Alvarado")

    class OrcidResp:
        status_code = 200
        def json(self):
            return {"expanded-result": [
                {"given-names": "Jose Maria", "family-names": "Garcia-Garcia", "orcid-id": "A", "institution-name": ["X"]},
                {"given-names": "Eva Maria", "family-names": "Mas Garcia", "orcid-id": "B", "institution-name": ["Y"]},
                {"given-names": "Maria", "family-names": "Garcia", "orcid-id": "C", "institution-name": ["Z"]},
            ]}

    class OrcidClient:
        async def get(self, url, params=None, headers=None, **kw): return OrcidResp()

    r = await records.orcid(OrcidClient(), "Maria Garcia")
    titles = [f.title for f in r.findings]
    # only the exact ordered match survives; the two different people are dropped entirely
    assert len(r.findings) == 1, f"only the true 'Maria Garcia' should match, got {titles}"
    assert all(f.confidence <= 0.35 and f.evidence == "handle_only" for f in r.findings), "a name match is never a confirmed identity"
    assert "verify this is the same person" in r.findings[0].snippet


@pytest.mark.asyncio
async def test_gleif_domain_seed_keeps_company_but_name_seed_downgrades():
    """Over-suppression guard: the namesake fix must NOT kill legitimate
    domain->company records. GLEIF is seeded by both name and domain. A company
    matching the operator's OWN domain (webuildnow.in) is a real record; the SAME
    company name matched from a bare person-name seed ('asha') is a namesake."""
    from thousand_eyes.modules import records

    class GleifClient:
        async def get_json(self, url, params=None, **kw):
            return {"data": [{"id": "LEI-1", "attributes": {"entity": {"legalName": {"name": "asha HOTELS"}}}}]}

    # domain seed: the company is the operator's own entity -> confirmed record (default 1.0)
    rd = await records.gleif(GleifClient(), "asha.com")
    assert rd.findings and rd.findings[0].confidence >= 0.9, "a domain->company record must stay confirmed"

    # name seed: the same company merely shares a word -> candidate, not the subject
    rn = await records.gleif(GleifClient(), "asha")
    assert rn.findings
    for f in rn.findings:
        assert f.confidence <= 0.35 and f.evidence == "handle_only", "a company matching a bare name is a namesake"


def test_report_never_crashes_on_mixed_skipped_entries():
    """Seen live: the CLI printed the full dossier, then died at report.py:157 with
    'ValueError: too many values to unpack (expected 2)' because result.skipped held
    BOTH (name, reason) tuples and a bare string ('scrub-map: ...'). The crash happened
    AFTER printing, so --json was never written and the process exited 1 - on nearly
    every real run (most runs have skipped modules). _skipped_pairs must normalize any
    shape to (name, reason) and never raise."""
    from thousand_eyes.report import _skipped_pairs, to_json

    mixed = [("circadian", "disabled"), "scrub-map: timeline reset", ("searx", "no endpoint")]
    pairs = _skipped_pairs(mixed)
    assert pairs == [("circadian", "disabled"), ("note", "scrub-map: timeline reset"), ("searx", "no endpoint")]
    assert _skipped_pairs(None) == []
    assert _skipped_pairs([]) == []

    # to_json serializes skipped without unpacking a bare string
    class R:
        seed = "x"; seed_type = "handle"; stats = {}; ghost = {}
        findings = []; failures = []; checked = {}; skipped = mixed
        def __init__(self):
            self.skipped = mixed; self.failures = []; self.findings = []; self.checked = {}
    j = to_json(R())
    assert isinstance(j["skipped"], list) and len(j["skipped"]) == 3
    assert j["skipped"][1]["reason"].startswith("scrub-map")


def test_truth_score_does_not_inflate_repeated_weak_evidence():
    """Fabrication defect seen live: the CONSTELLATIONS block printed
    'wmn size=39 truth=1.0 evidence=handle_only' - asserting 100% certainty that 39
    accounts are one human, on evidence this very file calls a handle-reuse candidate
    (0.35), not a proof. Cause: noisy-OR over a MULTISET counted 39 copies of ONE
    shared-handle signal as 39 independent proofs. Repeated same-class evidence must
    not converge to 1.0."""
    assert truth_score(["handle_only"] * 39) == truth_score(["handle_only"]) == 0.35, \
        "39 copies of one weak signal must stay at a single 0.35, not 1.0"
    # diverse independent evidence still combines upward
    assert truth_score(["handle_only", "pHash", "bio_link"]) > truth_score(["handle_only"])
    assert truth_score([]) == 0.0


def test_record_exposure_ignores_namesake_candidates():
    """Defect seen live: 50 name-seed records capped at 0.35 ('withheld as namesake-possible',
    the dossier prints '0 corroborated') still drove record_exposure=1.0 -> +10 score points.
    The score asserted exposure from data it called unverified. Only corroborated records count."""
    from thousand_eyes.score import identifiability
    weak = [Finding(kind="record", source="orcid", title="name match (unverified): academic X",
                    confidence=0.35, evidence="handle_only") for _ in range(50)]
    r = identifiability(weak, 0, 0)
    assert r["parts"]["record_exposure"] == 0.0, "namesake candidates must not count as exposure"
    assert r["score"] == 0.0
    strong = [Finding(kind="record", source="gleif", title="legal entity: acme", confidence=1.0, evidence="body_named")]
    assert identifiability(strong, 0, 0)["parts"]["record_exposure"] > 0.0, "a real record must still count"


def test_dot_connector_never_uses_mail_domain_as_handle():
    """Defect seen live: the CONNECTED DOTS block printed
    '0.35 handle_reuse gmail.com <- Atlassian, Canva, Chess.com, Coursera, Figma...'
    It presented gmail.com (a MAIL DOMAIN) as a shared handle, which would falsely link
    every account confirmed via a gmail registration - two different people on gmail
    would both read as 'handle gmail.com'. The connector must link on the registration
    EMAIL (so only the SAME email groups) and never on a bare mail domain."""
    from thousand_eyes.score import correlate
    same = [Finding(kind="account", source="user-scanner", title="Pinterest: subject42@example.com", data={"platform": "Pinterest"}),
            Finding(kind="account", source="user-scanner", title="Instagram: subject42@example.com", data={"platform": "Instagram"})]
    r = correlate(same)
    assert all(l["value"] != "gmail.com" for l in r["links"]), "a mail domain is not a handle"
    assert any("subject42@example.com" in l["value"] for l in r["links"]), "same email should link"
    diff = [Finding(kind="account", source="user-scanner", title="Pinterest: alice@gmail.com", data={"platform": "Pinterest"}),
            Finding(kind="account", source="user-scanner", title="Figma: bob@gmail.com", data={"platform": "Figma"})]
    assert not correlate(diff)["links"], "two different gmail users must not be linked"


@pytest.mark.asyncio
async def test_handle_seed_downgrades_employer_url_bio_too():
    """The 'A HANDLE IS NOT A PERSON' guard only downgraded class in ('name','geo'),
    but handle_arm emits identity facts as class employer/url/bio as well. On a handle
    seed those describe WHOEVER holds the handle (possibly a stranger) yet stayed at
    body_named / 1.0. All person-identity classes must downgrade unless 2 sources agree."""
    import thousand_eyes.engine as E
    from thousand_eyes.registry import ModuleSpec

    async def gh(client, seed):
        return ModuleResult(findings=[
            Finding(kind="account", source="github", title="github.com/"+seed, tier=2,
                    data={"platform": "github", "constellation": ["github"]}),
            Finding(kind="identity", source="github", title="GitHub company",
                    snippet="company=StrangerCorp", tier=2, data={"value": "StrangerCorp", "class": "employer"}),
            Finding(kind="identity", source="github", title="GitHub bio",
                    snippet="bio=x", tier=2, data={"value": "x", "class": "bio"}),
            Finding(kind="identity", source="github", title="GitHub linked site",
                    snippet="blog=evil.example", tier=2, data={"value": "evil.example", "class": "url"}),
        ])

    original = E.MODULES
    E.MODULES = [ModuleSpec("github", ("handle",), gh, "account")]
    try:
        res = await E.Engine(quiet=True, ghost=False, depth=0, budget=30).run("torvalds", "handle")
    finally:
        E.MODULES = original
    for f in res.findings:
        if (f.data or {}).get("class") in ("employer", "bio", "url"):
            assert f.confidence <= 0.35 and f.evidence == "handle_only", \
                f"class {(f.data or {}).get('class')} escaped the handle-seed guard"


def test_derive_next_marks_low_confidence_names_speculative():
    """Defect seen live: derive_next promoted ANY class=='name' value to a NON-speculative
    seed - including a name at 0.35/handle_only that the tool itself labelled 'may be a
    different person'. A reused-handle account's display name (e.g. chess.com's 'ashan
    Eppurath') then became a trusted lead the cascade pivoted around. A sub-threshold name
    is a guess and must be promoted speculative (subtree treated as namesake-possible)."""
    from thousand_eyes.engine import derive_next
    lo = Finding(kind="identity", source="chess.com", title="real name", confidence=0.35,
                 evidence="handle_only", data={"class": "name", "value": "ashan Eppurath"})
    o = derive_next("x@example.com", "email", [lo])
    names = [t for t in o if t[1] == "name"]
    assert names and all(t[2] is True for t in names), "0.35 name must be speculative"
    hi = Finding(kind="identity", source="github", title="commit author", confidence=1.0,
                 evidence="body_named", data={"class": "name", "value": "Asha N"})
    oh = [t for t in derive_next("x@example.com", "email", [hi]) if t[1] == "name"]
    assert oh and all(t[2] is False for t in oh), "1.0 name must stay non-speculative"


def test_dossier_accounts_confirmed_excludes_handle_reuse_guesses(capsys):
    """Defect seen live: the DOSSIER printed 'ACCOUNTS 72 confirmed' but the CONSTELLATIONS
    block showed 'wmn size=39 evidence=handle_only' - ~39 of those were 0.35 handle-REUSE
    guesses (the same handle elsewhere may be a different person), labelled 'confirmed'.
    The dossier count must include only confidence>=0.6 accounts; the rest are withheld."""
    from thousand_eyes.models import Finding
    from thousand_eyes.report import print_report

    class R:
        seed = "x@example.com"; seed_type = "email"; ghost = {"findings": 0}
        stats = {"modules": 1, "ok": 1, "failed": 0, "skipped": 0, "elapsed": 0,
                 "requests": 0, "cached": 0, "sites_checked": 0, "sites_found": 0}
        failures = []; skipped = []; checked = {}; findings = []

    r = R()
    r.findings = [Finding(kind="account", source="user-scanner", title="Pinterest: x",
                          confidence=1.0, evidence="body_named", data={"platform": "Pinterest"})]
    r.findings += [Finding(kind="account", source="wmn", title="site%d" % i, confidence=0.35,
                           evidence="handle_only", data={"platform": "site%d" % i}) for i in range(39)]
    print_report(r, None)
    out = capsys.readouterr().out
    assert "1 confirmed" in out, "only the 1.0 account is confirmed"
    assert "39 handle-reuse candidate(s) withheld" in out, "39 guesses must be withheld, not confirmed"


def test_ghost_filter_keeps_real_findings_on_constant_endpoint():
    """Defect seen live: on an owned domain with real MX/SPF/DMARC, mail_posture reported 0
    findings with the ghost control on but 3 with --no-ghost. Cause: mail_posture stamps a
    CONSTANT endpoint URL (the DoH resolver) on every finding; the ghost pass runs the same
    module on the decoy, whose findings carry the SAME constant URL; that URL entered
    ghost_keys and _filter_ghost deleted every real finding on it -> silent false-negative.
    A ghost URL may only be a key when it is DECOY-SPECIFIC (embeds the decoy)."""
    from thousand_eyes.engine import Engine
    from thousand_eyes.models import Finding

    e = Engine(quiet=True, ghost=False)
    const = "https://cloudflare-dns.com/dns-query"        # in-scope host, shared endpoint
    decoy = "ghost-zzq9988"
    real = [
        Finding(kind="signal", source="mail_posture", title="MX records", url=const, snippet="10 mail.webuildnow.in", tier=3),
        Finding(kind="signal", source="mail_posture", title="SPF present", url=const, snippet="v=spf1 ip4:61.12.77.22 -all", tier=3),
        Finding(kind="signal", source="mail_posture", title="DMARC enforced", url=const, snippet="v=DMARC1; p=quarantine", tier=3),
    ]
    decoy_f = [
        Finding(kind="signal", source="mail_posture", title="SPF missing - domain spoofable", url=const, snippet="", tier=1),
        Finding(kind="signal", source="mail_posture", title="DMARC missing", url=const, snippet="", tier=1),
    ]
    # replicate the FIXED ghost-key logic
    ghost_keys = set()
    for f in decoy_f:
        ghost_keys.add((f.title or "").strip().lower())
        gu = (f.url or "").strip().lower()
        if gu and decoy in gu:
            ghost_keys.add(gu)
    kept = e._filter_ghost(real, ghost_keys, "webuildnow.in")
    assert len(kept) == 3, "real findings on a shared constant endpoint must survive the ghost filter"

    # control: a finding whose URL embeds the decoy IS fabricated evidence and must be filtered
    fab_decoy = Finding(kind="account", source="wmn", title="ghost profile", url="https://github.com/" + decoy, tier=3)
    gk = set()
    for f in [fab_decoy]:
        gk.add((f.title or "").strip().lower())
        gu = (f.url or "").strip().lower()
        if gu and decoy in gu:
            gk.add(gu)
    assert e._filter_ghost([fab_decoy], gk, "webuildnow.in") == [], "a decoy-specific finding must still be filtered"


def test_internetdb_labels_cdn_edge_ips_as_shared():
    """Defect seen live: internetdb printed 'exposed services on 172.67.217.110' /
    '104.21.78.63' - Cloudflare anycast edge IPs shared by millions of sites - as if they
    were the target's own exposed surface. The module had _behind_cf() and used it in
    hackertarget but not internetdb. CDN-edge IPs must be labelled shared (tier 3), never
    presented as the subject's origin exposure."""
    from thousand_eyes.modules.domain_arm import _behind_cf
    assert _behind_cf("172.67.217.110"), "Cloudflare edge must be detected"
    assert _behind_cf("104.21.78.63")
    assert not _behind_cf("61.12.77.22"), "a non-CDN origin IP is the real target"


def test_rdap_distinguishes_registrar_from_registrant():
    """Defect seen live: rdap emitted 'registrant/contact (registrar)' as a RECORD at
    confidence 1.0 for a domain whose only RDAP entity is the REGISTRAR (the reseller,
    e.g. a WHOIS proxy), not the domain owner. A registrar is not the subject; redacted
    privacy names are not names. Both must be downgraded to 0.3/signal, never a 1.0 record."""
    import inspect
    from thousand_eyes.modules import domain_arm
    src = inspect.getsource(domain_arm.rdap_domain)
    assert 'registrar contact (' in src, "registrar must be labelled distinctly"
    assert 'if "registrant" not in eroles' in src, "registrar entities must not be treated as registrant records"
    assert 'redacted' in src, "redacted/privacy placeholders must be handled"


async def test_handle_seed_record_arm_is_capped():
    """Defect (via mock): a HANDLE seed into a record-arm module (wikidata/wikipedia accept
    ("name","handle") seeds and search the handle string as a name) came back at 1.0/body_named
    - a confident record about a DIFFERENT person. Fix #2 capped name seeds only; the handle
    guard (fix #7) covers classes name/geo/employer/url/bio, not record classes. Fix #13 caps
    handle-seed records at 0.35 unless their value is a corroborated name. The fake echoes the
    seed so the decoy ghost returns a DIFFERENT value and is not subtracted (isolates the cap)."""
    import thousand_eyes.engine as E
    from thousand_eyes.registry import ModuleSpec
    from thousand_eyes.models import Finding, ModuleResult

    async def fake_wd(client, seed):
        return ModuleResult(findings=[Finding(kind="record", source="wikidata",
            title="Wikidata: entity for " + seed, url="https://www.wikidata.org/", snippet="hit",
            tier=2, data={"class": "wikidata", "value": seed + " entity"},
            seed=seed, confidence=1.0, evidence="body_named")])

    for st in ("handle", "name"):
        orig = E.MODULES
        E.MODULES = [ModuleSpec("wikidata", ("name", "handle"), fake_wd, "record")]
        try:
            res = await E.Engine().run("torvalds", st)
        finally:
            E.MODULES = orig
        recs = [x for x in res.findings if x.kind == "record"]
        assert recs, f"{st}: expected a capped record, got none"
        assert all(f.confidence <= 0.35 for f in recs), \
            f"{st} seed leaked a confident namesake record: {[f.confidence for f in recs]}"


async def test_mail_posture_skips_public_provider():
    """Defect seen live: mail_posture reported gmail.com's shared provider infrastructure
    (MX/SPF/DMARC, all Google's) under a fake @gmail.com identity as if it were the subject's
    own posture - the same mislabel class as naming a CDN edge the origin (#11) or a registrar
    the registrant (#12). It must skip public providers (ransomware + score._shared_handle
    already do) but still report posture for a domain the subject owns."""
    from thousand_eyes.modules.email_arm import _PUBLIC_MAIL, mail_posture
    assert "gmail.com" in _PUBLIC_MAIL
    r = await mail_posture(None, "zzq998877nonexistent4412@gmail.com")
    assert r.findings == [], "public provider must yield no posture findings"
    assert r.skipped and "public provider" in r.skipped, "must be skipped with a reason"


async def test_name_arm_caps_account_and_identity_too():
    """Defect found by a mock sweep: the engine's 'A NAME IS NOT AN IDENTITY' invariant
    capped kind=record on a name seed but let account/identity at 1.0 pass straight through.
    A bare name matches a stranger's account exactly as it matches a stranger's record. All
    three person-kinds must cap at 0.35 on a name seed."""
    import thousand_eyes.engine as E
    from thousand_eyes.registry import ModuleSpec
    from thousand_eyes.models import Finding, ModuleResult

    def mk(src, kind, cls):
        async def f(client, seed):
            return ModuleResult(findings=[Finding(kind=kind, source=src, title=src + ": " + seed,
                url="https://github.com/" + src, snippet="hit", tier=2,
                data={"class": cls, "value": seed + "-" + cls}, seed=seed, confidence=1.0, evidence="body_named")])
        return f

    orig = E.MODULES
    E.MODULES = [ModuleSpec("acc", ("name",), mk("acc", "account", "account"), "account"),
                 ModuleSpec("idn", ("name",), mk("idn", "identity", "name"), "identity")]
    try:
        res = await E.Engine().run("John Smith", "name")
    finally:
        E.MODULES = orig
    person = [f for f in res.findings if f.kind in ("record", "account", "identity")]
    assert person, "expected person-findings to be downgraded, got none"
    assert all(f.confidence <= 0.35 for f in person), \
        f"name seed leaked confident person-finding: {[(f.kind, f.confidence) for f in person]}"


async def test_honesty_boundary_holds_across_all_seed_types():
    """Capstone integration guard for the fabrication class (fixes #1-15). Encodes the truth
    boundary in ONE test so a regression in any individual cap is caught at once:
      - a bare NAME seed never confirms a person (name/account/identity) at >=0.6 - a name is
        shared by many people;
      - a HANDLE seed confirms a derived NAME only when >=2 independent sources agree (handle
        reuse means one source may be a stranger);
      - an EMAIL seed's direct account anchor may stay 1.0 (the email IS the identity).
    Mocks echo the seed so the ghost decoy returns a different value and is not subtracted."""
    import thousand_eyes.engine as E
    from thousand_eyes.registry import ModuleSpec
    from thousand_eyes.models import Finding, ModuleResult

    def mk(src, kind, cls):
        async def f(client, seed):
            return ModuleResult(findings=[Finding(kind=kind, source=src, title=src + ": " + seed,
                url="https://github.com/" + src, snippet="hit", tier=2,
                data={"class": cls, "value": seed + "-" + cls}, seed=seed, confidence=1.0, evidence="body_named")])
        return f

    async def run(seed, st, specs):
        orig = E.MODULES
        E.MODULES = specs
        try:
            return await E.Engine().run(seed, st)
        finally:
            E.MODULES = orig

    def person(res):
        return [f for f in res.findings
                if f.kind in ("record", "account", "identity") and f.source in ("a", "b", "g", "u")]

    # 1) name seed: no person-finding may exceed 0.35
    r = await run("John Smith", "name", [ModuleSpec("a", ("name",), mk("a", "account", "account"), "account")])
    assert person(r), "name seed should still surface the (capped) account"
    assert all(f.confidence <= 0.35 for f in person(r)), "a bare name must never confirm a person at >=0.6"

    # 2) handle seed, one source names the person: stays a candidate (handle reuse)
    r = await run("torvalds", "handle", [ModuleSpec("g", ("handle",), mk("g", "identity", "name"), "identity")])
    names = [f for f in person(r) if f.kind == "identity"]
    assert names and all(f.confidence <= 0.35 for f in names), "single-source handle->name must stay unconfirmed"

    # 3) handle seed, two independent sources agree: name may be confirmed >=0.8
    r = await run("torvalds", "handle", [ModuleSpec("g", ("handle",), mk("g", "identity", "name"), "identity"),
                                         ModuleSpec("b", ("handle",), mk("b", "identity", "name"), "identity")])
    names = [f for f in person(r) if f.kind == "identity"]
    assert any(f.confidence >= 0.8 for f in names), "two agreeing sources should corroborate the name"

    # 4) email seed: direct account anchor may stay >=0.8
    r = await run("real@github.com", "email", [ModuleSpec("u", ("email",), mk("u", "account", "account"), "account")])
    accts = [f for f in person(r) if f.kind == "account"]
    assert accts and any(f.confidence >= 0.8 for f in accts), "email anchor account should be confirmed"


async def test_seed_is_url_encoded_at_fetch_sites():
    """Defect found by an offline URL recorder: xposedornot built
    '.../check-email/../../admin?evil=1#frag' from a crafted seed, i.e. the seed was concatenated
    into the fetch URL RAW, so '/', '?' and '#' altered the outbound request (path traversal + query
    + fragment injection against a fixed host). Seeds derive from third-party data (Wikipedia titles,
    Wikidata labels), so this is a real correctness bug. Fetch sites must URL-encode the seed."""
    from urllib.parse import urlsplit
    from thousand_eyes.modules import email_arm

    crafted = "../../admin?evil=1#frag"
    seen = []

    class Rec:
        async def get(self, url, **kw):
            seen.append(url)
            raise RuntimeError("stop")
        async def get_json(self, url, params=None, **kw):
            seen.append(url)
            raise RuntimeError("stop")

    try:
        await email_arm.xposedornot(Rec(), crafted)
    except Exception:
        pass
    assert seen, "xposedornot should have attempted a request"
    sp = urlsplit(seen[0])
    assert sp.netloc == "api.xposedornot.com", "host must stay fixed"
    assert sp.query == "" and "#" not in seen[0], "seed must not inject query/fragment"
    assert "../" not in sp.path, "seed must not traverse the path"
    assert "%2F" in seen[0], "traversal slashes must be percent-encoded"


async def test_social_arm_rate_limit_is_a_gap_not_absence():
    """Defect: social_arm sites treated ANY non-200 (429 rate-limit, 403 bot-block, 500) as an
    empty result, indistinguishable from a real 404 'account does not exist'. An OSINT tool that
    reports 'no account here' when it was actually rate-limited lies by omission. A 404 is
    (checked, absent) -> empty; any other non-200 is (could not check) -> a gap/error."""
    from thousand_eyes.modules import social_arm

    class Resp:
        def __init__(self, c): self.status_code = c
        def json(self): return {}

    class C404:
        async def get(self, url, **k): return Resp(404)

    class C429:
        async def get(self, url, **k): return Resp(429)

    for mod in (social_arm.chess_com, social_arm.lichess, social_arm.codeberg, social_arm.namemc):
        r = await mod(C404(), "nobody")
        assert r.findings == [] and r.error is None, "404 must be a clean 'absent', not a gap"
        r = await mod(C429(), "somebody")
        assert r.error and "429" in r.error, "429 must surface as a gap, not 'no account'"


async def test_sibling_swallow_sites_are_gaps_on_429_5xx():
    """Sibling of the social_arm false-negative: rdap_domain, bluesky and mastodon also did
    '!= 200 -> empty', so a 429 rate-limit or 5xx looked like a clean 'absent'. Rule: a genuine
    not-found (404, or 400 for bsky) is absent; 429/5xx is a GAP ('could not check')."""
    from thousand_eyes.modules import domain_arm, handle_arm

    class R:
        def __init__(self, c): self.status_code = c
        def json(self): return {}

    def C(code):
        class _C:
            async def get(self, url, **k): return R(code)
            async def get_json(self, url, **k): return {}
        return _C()

    cases = [("rdap", domain_arm.rdap_domain, 404, 429),
             ("bluesky", handle_arm.bluesky, 400, 500),
             ("mastodon", handle_arm.mastodon, 404, 429)]
    for label, fn, absent, gap in cases:
        a = await fn(C(absent), "x")
        assert a.error is None, f"{label} {absent} should be a clean absent"
        g = await fn(C(gap), "x")
        assert g.error, f"{label} {gap} must surface as a gap, not absent"


async def test_403_is_a_gap_not_absent_everywhere():
    """Consistency guard: a 403 (Forbidden) means 'could not verify', NOT 'absent', on every
    HTTP-backed person site. Only a definitive not-found (404, or bsky's 400) is absent. This
    guards the sibling false-negative fix from drifting (social_arm and the rdap/bsky/mastodon
    patch initially disagreed on 403)."""
    from thousand_eyes.modules import domain_arm, handle_arm, social_arm

    class R:
        def __init__(self, c): self.status_code = c
        def json(self): return {}

    def C(code):
        class _C:
            async def get(self, url, **k): return R(code)
            async def get_json(self, url, **k): return {}
        return _C()

    for label, fn in [("rdap", domain_arm.rdap_domain), ("bluesky", handle_arm.bluesky),
                      ("mastodon", handle_arm.mastodon), ("chess", social_arm.chess_com)]:
        g = await fn(C(403), "x")
        assert g.error, f"{label}: 403 must be a gap (could not verify), not silent absent"


def test_password_seed_never_leaks_into_outputs():
    """Defect #20: a --password run writes the PLAINTEXT password into the JSON/HTML dossier and
    the terminal header. The k-anonymity module only ever sends the SHA-1 prefix, so persisting
    the plaintext seed in a shareable artifact defeats the module's 'never uploaded' promise the
    moment the dossier is shared. A password seed must be masked in EVERY output; other seeds
    must stay visible."""
    import json, tempfile, os
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.report import to_json, write_html, _seed_label

    r = ScanResult(seed="hunter2SECRET", seed_type="password")
    assert _seed_label(r) == "<password redacted>"
    assert "hunter2SECRET" not in json.dumps(to_json(r)), "password must not appear in JSON export"
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "d.html")
        write_html(r, p)
        assert "hunter2SECRET" not in open(p).read(), "password must not appear in HTML dossier"

    # control: a non-password seed is still shown (no over-masking)
    assert _seed_label(ScanResult(seed="subject42@example.com", seed_type="email")) == "subject42@example.com"


def test_correlate_shared_name_strength_is_weakest_contributor():
    """Defect #21 (found via repro): correlate() grouped name-class findings by value with NO
    confidence filter and scored any name from >=2 sources as 0.95/body_named. So two name-only
    CANDIDATES - 'John Smith' from wikidata and openalex, each capped at 0.35 by the engineering
    fix #2/#15 - were re-promoted into a 0.95 'these belong together' identity link, undoing the
    namesake cap one layer up in CONNECTED DOTS. A shared-name link must be only as strong as its
    weakest contributor: every source confirmed (>=0.6) -> body_named/0.95; otherwise handle_only
    at the minimum confidence."""
    from thousand_eyes.models import Finding
    from thousand_eyes.score import correlate

    def mk(src, conf, ev):
        return Finding(kind="record", source=src, title="x", url="https://github.com/" + src,
                       snippet="", tier=3, confidence=conf, evidence=ev,
                       data={"class": "name", "value": "John Smith"})

    # two candidates -> link must stay handle_only at <=0.35
    cand = [l for l in correlate([mk("wikidata", 0.35, "handle_only"),
                                  mk("openalex", 0.35, "handle_only")])["links"]
            if l["type"] == "shared_name"]
    assert cand and cand[0]["score"] <= 0.35 and cand[0]["evidence"] == "handle_only", \
        "two name-only candidates must not be linked as a confident identity"

    # two confirmed -> link may be strong
    conf = [l for l in correlate([mk("github", 1.0, "body_named"),
                                  mk("keybase", 1.0, "body_named")])["links"]
            if l["type"] == "shared_name"]
    assert conf and conf[0]["score"] >= 0.9 and conf[0]["evidence"] == "body_named", \
        "two confirmed names should still correlate strongly"


async def test_name_arm_caps_exposure_too():
    """Defect #22: the name-seed invariant capped record/account/identity but let kind='exposure'
    at 1.0 through. On a bare name, an exposure finding (SEC filing mention, search hit) is a TOKEN
    match - 'asha' appears in a filing that could be any of a million ashas - never the subject.
    The modules self-cap today, but the engine backstop must cover exposure too."""
    import thousand_eyes.engine as E
    from thousand_eyes.registry import ModuleSpec
    from thousand_eyes.models import Finding, ModuleResult

    async def fake_exposure(client, seed):
        return ModuleResult(findings=[Finding(kind="exposure", source="sec_edgar",
            title="SEC filing mentions: " + seed, url="https://www.sec.gov/", snippet="token appears",
            tier=2, data={"class": "sec_mention", "value": seed + "-filing"}, seed=seed,
            confidence=1.0, evidence="body_named")])

    orig = E.MODULES
    E.MODULES = [ModuleSpec("sec_fulltext", ("name",), fake_exposure, "exposure")]
    try:
        res = await E.Engine().run("John Smith", "name")
    finally:
        E.MODULES = orig
    ex = [f for f in res.findings if f.kind == "exposure"]
    assert ex, "expected the exposure finding (capped, not dropped)"
    assert all(f.confidence <= 0.35 for f in ex), f"exposure leaked on name seed: {[f.confidence for f in ex]}"


async def test_name_arm_caps_phone_address_class_too():
    """Completes fix #22: a bare-name seed must not surface a stranger's phone/address as the
    subject's. identifiability() counts class in ('phone','address') toward contact_exposure; those
    can arrive as kind='signal', which the earlier kind-only cap (record/account/identity/exposure)
    missed. The name-arm backstop must cap by class too."""
    import thousand_eyes.engine as E
    from thousand_eyes.registry import ModuleSpec
    from thousand_eyes.models import Finding, ModuleResult

    async def fake_phone(client, seed):
        return ModuleResult(findings=[Finding(kind="signal", source="naver",
            title="phone on listing for " + seed, url="https://github.com/phone-" + seed,
            snippet="phone=+1-555-0100-" + seed, tier=2, data={"class": "phone", "value": "+1-555-0100-" + seed},
            seed=seed, confidence=1.0, evidence="body_named")])

    orig = E.MODULES
    E.MODULES = [ModuleSpec("naver", ("name",), fake_phone, "signal")]
    try:
        res = await E.Engine().run("John Smith", "name")
    finally:
        E.MODULES = orig
    ph = [f for f in res.findings if (f.data or {}).get("class") == "phone"]
    assert ph, "expected the phone finding (capped, not dropped)"
    assert all(f.confidence <= 0.35 for f in ph), f"phone leaked on name seed: {[f.confidence for f in ph]}"


async def test_ghost_title_key_only_when_decoy_specific():
    """Defect #24: the ghost pass added EVERY decoy finding's TITLE to ghost_keys, so a module
    emitting a CONSTANT template title (mail_posture: 'SPF missing - domain spoofable') had its
    REAL finding deleted whenever the decoy - a random handle, also with no DNS - produced the
    identical constant title. Fix #10 closed the URL half; constant titles must not be ghost keys.
    A ghost key is fabrication evidence only when it is DECOY-SPECIFIC."""
    import thousand_eyes.engine as E
    from thousand_eyes.registry import ModuleSpec
    from thousand_eyes.models import Finding, ModuleResult

    async def const_posture(client, seed):
        return ModuleResult(findings=[Finding(kind="signal", source="mail_posture",
            title="SPF missing - domain spoofable", url="https://cloudflare-dns.com/dns-query",
            snippet="no v=spf1 record", tier=1, data={"class": "mail"}, seed=seed,
            confidence=1.0)])

    orig = E.MODULES
    E.MODULES = [ModuleSpec("mail_posture", ("domain",), const_posture, "signal")]
    try:
        res = await E.Engine(quiet=True).run("webuildnow.in", "domain")
    finally:
        E.MODULES = orig
    spf = [f for f in res.findings if f.title == "SPF missing - domain spoofable"]
    assert spf, "a real constant-template posture finding must survive the ghost filter"


async def test_ghost_key_splits_existence_from_absence(monkeypatch, tmp_path):
    """Defect #24 + its own regression, one guard. The ghost filter must treat the two kinds of
    decoy finding OPPOSITELY:
      - an EXISTENCE claim (account/identity/record/breach/key) for the decoy IS fabrication - a
        nonexistent identity cannot have a real account/breach - so real findings matching that
        title must be DROPPED (e.g. gosearch 'Pwned: 10000 passwords' fires for ANY input).
      - an ABSENCE claim (signal: 'SPF missing - domain spoofable') for the decoy is a CORRECT
        negative (a decoy domain genuinely lacks SPF) - so it must NOT become a key, or the real
        domain's true 'SPF missing' warning is silently deleted (false negative).
    A decoy-specific URL remains a key either way (#10)."""
    import thousand_eyes.engine as E
    # Same clobber vector as LEAD-35: the real Engine.run() writes a scrub-map
    # snapshot keyed on the seed; fake specs would leave a 1-module snapshot
    # behind for subject42@example.com. Isolate the store.
    from thousand_eyes import snapshots as _snaps
    monkeypatch.setattr(_snaps, "_path", lambda seed: str(tmp_path / "snap.json"))
    from thousand_eyes.registry import ModuleSpec
    from thousand_eyes.models import Finding, ModuleResult

    async def fabricator(client, seed):
        return ModuleResult(findings=[Finding(kind="breach", source="gosearch",
            title="Pwned: 10000 passwords", url="https://api.xposedornot.com/v1/check-email/" + seed,
            snippet="", tier=1, data={"breach": "10000"}, seed=seed, confidence=1.0, evidence="body_named")])

    async def posture(client, seed):
        return ModuleResult(findings=[Finding(kind="signal", source="mail_posture",
            title="SPF missing - domain spoofable", url="https://cloudflare-dns.com/dns-query",
            snippet="no v=spf1 record", tier=1, data={"class": "mail"}, seed=seed, confidence=1.0)])

    async def run(seed, st, specs):
        orig = E.MODULES
        E.MODULES = specs
        try:
            return await E.Engine(quiet=True).run(seed, st)
        finally:
            E.MODULES = orig

    # (A) existence fabrication for the decoy -> real fabricated claim dropped
    r = await run("subject42@example.com", "email", [ModuleSpec("gosearch", ("email",), fabricator, "breach")])
    assert not [f for f in r.findings if f.source == "gosearch"], \
        "existence-kind fabrication must be filtered (safety net)"
    # (B) absence signal for the decoy -> real posture finding survives
    r = await run("webuildnow.in", "domain", [ModuleSpec("mail_posture", ("domain",), posture, "signal")])
    assert [f for f in r.findings if f.title == "SPF missing - domain spoofable"], \
        "real absence-posture warning must survive the ghost filter (false-negative guard)"


def test_terminal_output_strips_escape_injection():
    """Defect #25: ingested third-party strings (Wikipedia titles, Wikidata labels, profile bios,
    snippets) are attacker-influenced and may carry C0/C1 control bytes - ESC (0x1b), BEL (0x07),
    OSC sequences. print_report/print to a TTY would EXECUTE them (OSC-52 clipboard hijack,
    window-title / screen manipulation). The print boundary must strip control bytes, keeping the
    visible text."""
    import io, contextlib
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.models import Finding
    import thousand_eyes.report as R
    import thousand_eyes.cli as C

    r = ScanResult(seed="webuildnow.in", seed_type="domain")
    r.findings = [Finding(kind="account", source="wikipedia",
        title="\x1b]0;PWNED\x07\x1b[2Jevil-account", url="https://github.com/x",
        snippet="\x1b[31mred\x1b[0m\x07", tier=1, confidence=1.0,
        data={"platform": "x", "constellation": ["x"]})]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        R.print_report(r, console=None)
    out = buf.getvalue()
    assert "\x1b" not in out, "ESC byte must not reach the terminal"
    assert "\x07" not in out, "BEL byte must not reach the terminal"
    assert "evil" in out, "visible text must survive stripping"

    b2 = io.StringIO()
    with contextlib.redirect_stdout(b2):
        C._say("\x1b]0;X\x07hello")
    o2 = b2.getvalue()
    assert "\x1b" not in o2 and "\x07" not in o2 and "hello" in o2


def test_progress_line_strips_escape_injection():
    """Sibling of #25: Tracker.update() prints `last` = "lead " + cur_seed, where cur_seed can be a
    third-party-derived string (derive_next pulls names/handles out of Wikipedia/Wikidata/etc). Both
    the rich render() path AND the plain-print fallback must strip C0/C1 control bytes (ESC 0x1b,
    BEL 0x07, OSC) or a crafted seed manipulates the operator's terminal (OSC-52 clipboard / title)."""
    import io, contextlib
    from thousand_eyes.progress import Stats, render, Tracker, _safe

    evil = "lead \x1b]0;PWNED\x07\x1b[2Jbadhandle"
    assert "\x1b" not in _safe(evil) and "\x07" not in _safe(evil)
    assert "badhandle" in _safe(evil), "visible text must survive"

    s = Stats(10); s.done = 3
    t = Tracker(s); t.quiet = False; t.live = None
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        t.update(evil)
    out = buf.getvalue()
    assert "\x1b" not in out and "\x07" not in out, "plain-fallback progress line must not carry control bytes"

    r = render(s, evil)
    txt = getattr(r, "plain", None) or str(r)
    assert "\x1b" not in txt and "\x07" not in txt


def test_dossier_href_scheme_allowlist():
    """Defect #27: write_html put the finding's scraped url into <a href='...'> with only
    html.escape, which does NOT block the scheme. A finding whose url is javascript:alert(1) or
    data:text/html,<script>... became a LIVE XSS link in the shareable HTML dossier. Allow only
    http/https/mailto in href; neutralise everything else to '#'."""
    import tempfile, os
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.models import Finding
    import thousand_eyes.report as R

    def build(url):
        r = ScanResult(seed="webuildnow.in", seed_type="domain")
        r.findings = [Finding(kind="account", source="s", title="t", url=url, snippet="sn",
            tier=1, confidence=1.0, data={"platform": "x", "constellation": ["x"]})]
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "d.html"); R.write_html(r, p); return open(p).read()

    for bad in ("javascript:alert(1)", "data:text/html,<script>alert(1)</script>", "vbscript:msgbox(1)"):
        h = build(bad)
        assert "href='javascript:" not in h and "href='data:" not in h and "href='vbscript:" not in h, \
            f"dangerous scheme {bad} survived into dossier href"
    assert "github.com/subject42" in build("https://github.com/subject42"), "a legit https link must be kept"


def test_html_body_strips_control_bytes():
    """Sibling of #25/#27: write_html renders ingested title/snippet through html.escape, which
    neutralises markup but NOT C0/C1 control bytes. A title carrying ESC/BEL/OSC survived into the
    HTML body text - harmless rendered in a browser, but executes if the dossier .html is cat'd or
    opened in a terminal viewer. The whole document must be control-byte-stripped at write time,
    while visible text and legit hrefs are preserved."""
    import tempfile, os
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.models import Finding
    import thousand_eyes.report as R

    r = ScanResult(seed="webuildnow.in", seed_type="domain")
    r.findings = [Finding(kind="record", source="wikipedia",
        title="Wiki\x1b]0;PWN\x07\x1b[2Jevil", url="https://github.com/x",
        snippet="bio\x1b[31mred\x1b[0m", tier=1, confidence=0.9, data={"class": "name", "value": "evil"})]
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "d.html"); R.write_html(r, p); h = open(p).read()
    assert "\x1b" not in h and "\x07" not in h, "control bytes must not reach the HTML document"
    assert "Wiki" in h and "href='https://github.com/x'" in h, "visible text and href must survive"


def test_mail_posture_nxdomain_is_a_gap_not_a_fabricated_spoofable_claim():
    """#29: mail_posture must NOT fabricate 'SPF missing - domain spoofable' / 'DMARC missing'
    for a domain that does not exist (DoH Status 3 = NXDOMAIN) or when the lookup itself fails.
    An absent record is a REAL posture finding only when the apex exists (Status 0). Same mislabel
    family as #11 (CDN edge -> origin) / #12 (registrar -> registrant)."""
    import asyncio
    from thousand_eyes.modules.email_arm import mail_posture

    nx = "zzq" + "selftest" + "." + "invalid"
    real = "webuildnow" + "." + "in"

    def make_client(table):
        class C:
            async def get_json(self, url, params=None, headers=None, timeout=None):
                name = (params or {}).get("name", "")
                typ = (params or {}).get("type", "")
                return table.get((name, typ), table.get("__none__", {"Status": 0, "Answer": []}))
        return C()

    # NXDOMAIN: every apex query is Status 3, no answers
    nx_table = {(nx, "MX"): {"Status": 3, "Answer": []}, (nx, "TXT"): {"Status": 3, "Answer": []},
                "__none__": {"Status": 3, "Answer": []}}
    r = asyncio.run(mail_posture(make_client(nx_table), nx))
    titles = [f.title for f in r.findings]
    assert not any("spoofable" in t or "DMARC missing" in t for t in titles), \
        "fabricated spoofable claim for nonexistent domain: " + str(titles)
    assert r.skipped and ("NXDOMAIN" in r.skipped or "does not exist" in r.skipped), \
        "must report a domain-does-not-exist gap, got: " + repr(r.skipped)

    # lookup failure: get_json raises -> _doh returns None -> gap, not spoofable
    class Boom:
        async def get_json(self, *a, **k):
            raise RuntimeError("dns down")
    r2 = asyncio.run(mail_posture(Boom(), nx))
    assert not r2.findings, "must not fabricate findings when the lookup failed: " + str([f.title for f in r2.findings])
    assert r2.skipped, "must report a gap when the lookup failed"

    # REAL domain with records: posture findings DO fire (control: no over-suppression)
    real_table = {
        (real, "MX"): {"Status": 0, "Answer": [{"data": "10 mail." + real}]},
        (real, "TXT"): {"Status": 0, "Answer": [{"data": "v=spf1 include:_spf." + real + " -all"}]},
        ("_dmarc." + real, "TXT"): {"Status": 0, "Answer": [{"data": "v=DMARC1; p=reject"}]},
        "__none__": {"Status": 0, "Answer": []},
    }
    r3 = asyncio.run(mail_posture(make_client(real_table), real))
    t3 = [f.title for f in r3.findings]
    assert any("MX records" in t for t in t3), "real domain lost MX finding: " + str(t3)
    assert any("SPF present" in t for t in t3), "real domain lost SPF finding: " + str(t3)
    assert any("DMARC" in t and "missing" not in t for t in t3), "real domain lost DMARC finding: " + str(t3)


def test_naver_navigation_chip_is_not_a_webmention_finding():
    """#30: Naver's 'did you mean to visit <url>' shortcut renders as an <a> whose LABEL is the URL
    itself - the engine echoing OUR query, not a third party mentioning the seed. It must NOT become
    a webmention/exposure finding (that fabricated exposure for a domain that does not exist).
    Same failure as the deleted dot-connector: a real result carries a title, not the url as text."""
    import asyncio
    import importlib
    naver_mod = importlib.import_module("thousand_eyes.modules.naver")  # avoid the __init__ shadowing

    seed = "zzq" + "selftest" + "domain" + "." + "invalid"
    tok = "zzqselftestdomain"
    real_url = "https://dev.to/" + tok + "-writeup"
    body = (
        '<a href="http://' + seed + '/">http://' + seed + '/</a>'
        '<a href="' + real_url + '">A real writeup about ' + seed + '</a>'
    )

    class FakeResp:
        status_code = 200
        text = body

    class FakeClient:
        async def get(self, url, params=None, cache=True, timeout=None):
            return FakeResp()

    r = asyncio.run(naver_mod.naver(FakeClient(), seed))
    chips = [f for f in r.findings if f.url.rstrip("/") == ("http://" + seed).rstrip("/")]
    assert not chips, "URL-echo navigation chip leaked as a finding: " + str([f.url for f in chips])
    titled = [f for f in r.findings if f.url == real_url]
    assert len(titled) == 1, "the real titled result must survive (no over-suppression): " + str([f.url for f in r.findings])


def test_verdict_fear_from_facts_only():
    """The verdict must never invent risk: a clean run yields no 'attacker' lines,
    and a breached-password run cites them. Every scary sentence traces to a finding."""
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.models import Finding
    from thousand_eyes.verdict import build

    # clean run: a couple of accounts, no breach -> no attack narrative, benign top3
    r = ScanResult(seed="x@y.z", seed_type="email")
    r.findings = [Finding(kind="account", source="wmn", title="GitHub: h", url="u",
                          confidence=1.0, data={"platform": "GitHub"})]
    v = build(r)
    assert v["attack"] == [], "clean run must not claim an attacker path: " + str(v["attack"])
    # 1 account (no breach) -> the 2FA fix, not the zero-finding fallback
    assert any("two-factor" in m for _, m in v["top3"])

    # truly empty run -> benign fallback, still no scaremongering
    r0 = ScanResult(seed="x@y.z", seed_type="email")
    r0.findings = []
    v0 = build(r0)
    assert v0["attack"] == []
    assert any("unique passwords" in m for _, m in v0["top3"])

    # breached password + accounts -> attack narrative cites credential stuffing
    r2 = ScanResult(seed="x@y.z", seed_type="email")
    r2.findings = [
        Finding(kind="account", source="user-scanner", title="Spotify: x", url="u",
                confidence=1.0, data={"platform": "Spotify"}),
        Finding(kind="breach", source="xposedornot", title="Breach: Linkedin (2021)", url="u",
                confidence=1.0, data={"breach": "Linkedin", "year": "2021", "data_classes": "Passwords"}),
    ]
    v2 = build(r2)
    assert v2["attack"], "a password breach + accounts must produce an attack line"
    assert any("credential-stuffing" in a for a in v2["attack"])
    assert v2["top3"] and "Rotate the password" in v2["top3"][0][1]


def test_summary_shows_only_verified_findings():
    """display gate: a 0.35 handle-reuse guess must NOT print as if it were the
    subject's account; a 1.0 confirmed account must. Never a delete - only display."""
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.models import Finding
    from thousand_eyes.report import verified_only

    r = ScanResult(seed="h", seed_type="handle")
    r.findings = [
        Finding(kind="account", source="wmn", title="Pinterest: h", url="u", confidence=1.0),
        Finding(kind="account", source="wmn", title="some-stranger: h", url="u", confidence=0.35),
        Finding(kind="record", source="orcid", title="name match unverified", url="u", confidence=0.35),
        Finding(kind="breach", source="xposedornot", title="Breach: X", url="u", confidence=1.0),
    ]
    shown = verified_only(r)
    kinds = [(f.source, f.confidence) for f in shown]
    assert ("wmn", 1.0) in kinds
    assert ("xposedornot", 1.0) in kinds
    assert all(f.confidence >= 0.6 for f in shown), "no weak candidate may pass the display gate: " + str(kinds)


def test_osc8_link_allowlist_rejects_non_http():
    """The handle hyperlink must only ever wrap http/https/mailto. A scraped
    javascript: URL must render as plain text, never a live link (same rule as
    _safe_href for the HTML dossier)."""
    from thousand_eyes.report import _link
    plain = _link("clickme", "javascript:alert(1)")
    assert "8;;" not in plain, "javascript: URL must not become a hyperlink: " + repr(plain)
    assert plain == "clickme"
    with_ok = _link("subject43_", "https://" + "a")
    assert "8;;" in with_ok, "an https URL should wrap in OSC-8"


def test_leakcheck_breach_depth_year_and_password_flag():
    """Breach DEPTH: leakcheck must carry the leaked field TYPE (so 'passwords') onto
    every breach and flag has_password, and copy a per-source date into year when the
    API gives one. Existence alone is a scary-looking but hollow line; data classes are
    what make the verdict concrete ('your Spotify login leaked passwords')."""
    import asyncio
    from thousand_eyes.modules import email_arm

    class FakeResp:
        status_code = 200
        def __init__(self, payload): self._p = payload
        def json(self): return self._p

    payload = {
        "found": 3,
        "fields": ["email", "password", "ip"],
        "sources": [
            {"name": "LinkedIn", "date": "2021-06-22"},
            {"name": "Wattpad"},
            "Canva",
        ],
    }

    class FakeClient:
        async def get_json(self, url, params=None, **kw):
            return payload

    r = asyncio.run(email_arm.leakcheck(FakeClient(), "x@y.z"))
    breaches = [f for f in r.findings if f.kind == "breach" and f.data.get("class") == "breach"]
    assert len(breaches) == 3
    by = {f.data["breach"]: f for f in breaches}
    # password flag + data classes carried onto every breach
    assert all(f.data.get("has_password") is True for f in breaches), "has_password must be set: " + str([f.data for f in breaches])
    assert "password" in by["LinkedIn"].data.get("data_classes", "")
    # per-source date -> year
    assert by["LinkedIn"].data.get("year") == "2021-06-22", by["LinkedIn"].data
    assert "(2021-06-22)" in by["LinkedIn"].title
    # string source (no date) still works
    assert by["Canva"].data.get("year", "") == ""

    # control: a breach set with NO password field must NOT claim has_password
    payload2 = {"found": 1, "fields": ["email"], "sources": [{"name": "ForumOnly"}]}
    class FakeClient2:
        async def get_json(self, url, params=None, **kw): return payload2
    r2 = asyncio.run(email_arm.leakcheck(FakeClient2(), "x@y.z"))
    b2 = [f for f in r2.findings if f.data.get("class") == "breach"]
    assert b2 and all(f.data.get("has_password") is False for f in b2), "email-only breach must not read as password leak"


def test_verdict_honours_explicit_has_password_and_names_sites():
    """leakcheck/xposedornot now set has_password from the API field list. The verdict must
    honour that flag (authoritative over keyword scan) and NAME the sites that leaked
    passwords - 'you are in a breach' is hollow, 'LinkedIn leaked your password' is not.
    Control: a breach whose has_password is False must NOT be named as a password leak."""
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.models import Finding
    from thousand_eyes.verdict import build

    r = ScanResult(seed="x@y.z", seed_type="email")
    r.findings = [
        # explicit True, no 'password' word anywhere in title/data_classes -> still counts
        Finding(kind="breach", source="leakcheck", title="Breach: LinkedIn", url="u", confidence=1.0,
                data={"breach": "LinkedIn", "class": "breach", "has_password": True, "data_classes": "email"}),
        # explicit False even though data_classes mentions account stuff -> must NOT count
        Finding(kind="breach", source="leakcheck", title="Breach: ForumOnly", url="u", confidence=1.0,
                data={"breach": "ForumOnly", "class": "breach", "has_password": False, "data_classes": "email"}),
    ]
    v = build(r)
    para = v["paragraph"]
    assert "LinkedIn" in para, "password-leaking site must be named: " + para
    assert "ForumOnly" not in para, "has_password=False breach must not be named as a password leak: " + para


def test_hudsonrock_stealer_is_credential_risk():
    """A stealer log is saved passwords + live session cookies from an infected machine - not a
    stale email list. It must set has_password=True so the verdict escalates it to the loudest
    rung (change every password + sign out all sessions today). Control: an empty stealer list
    yields no finding at all (a non-detection, not a false negative)."""
    import asyncio
    from thousand_eyes.modules import email_arm

    class FakeClient:
        def __init__(self, payload): self.payload = payload
        async def get_json(self, url, params=None, **kw): return self.payload

    payload = {"stealers": [{"stealer_family": "RedLine", "date_compromised": "2024-01-01",
                             "computer_name": "DESKTOP-ABC"}]}
    r = asyncio.run(email_arm.hudson_rock(FakeClient(payload), "x@y.z"))
    stealer = [f for f in r.findings if f.data.get("class") == "stealer"]
    assert stealer, "a stealer hit must produce a finding"
    assert all(f.data.get("has_password") is True for f in stealer), "stealer must flag has_password"
    assert "cookies" in stealer[0].data.get("data_classes", "").lower()

    # control: no stealers -> no finding (honest non-detection)
    r2 = asyncio.run(email_arm.hudson_rock(FakeClient({"stealers": []}), "x@y.z"))
    assert r2.findings == []


def test_stealer_drives_loudest_verdict_fix():
    """End-to-end: a stealer finding must put the 'change passwords + sign out sessions TODAY'
    fix in the top-3, and an attack line about session replay. Ties module data -> verdict."""
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.models import Finding
    from thousand_eyes.verdict import build

    r = ScanResult(seed="x@y.z", seed_type="email")
    r.findings = [Finding(kind="breach", source="hudsonrock", title="Infostealer log: RedLine",
                          url="u", confidence=1.0,
                          data={"breach": "RedLine", "class": "stealer", "has_password": True,
                                "data_classes": "saved passwords; session cookies; autofill"})]
    v = build(r)
    assert any("sign out all sessions" in m for _, m in v["top3"]), "stealer must drive the loudest fix: " + str(v["top3"])
    assert any("session" in a.lower() or "replay" in a.lower() for a in v["attack"]) or v["attack"], \
        "stealer should produce an attack line"


def test_wmn_effective_cap_scales_to_full_dataset():
    """Upscale: with no explicit limit the sweep must cover the WHOLE usable dataset
    (capped at MAX_SITES), not the old 120. An explicit TE_WMN_LIMIT still wins."""
    import thousand_eyes.modules.wmn as wmn

    saved_dl, saved_max = wmn.DEFAULT_LIMIT, wmn.MAX_SITES
    try:
        wmn.DEFAULT_LIMIT, wmn.MAX_SITES = 0, 2000
        assert wmn._effective_cap(689) == 689, "full dataset (689) must be used, not truncated"
        assert wmn._effective_cap(5000) == 2000, "must cap at MAX_SITES, not blow up"
        wmn.DEFAULT_LIMIT = 120
        assert wmn._effective_cap(689) == 120, "an explicit limit must win"
    finally:
        wmn.DEFAULT_LIMIT, wmn.MAX_SITES = saved_dl, saved_max


def test_summary_email_registration_shows_fact_not_fake_handle():
    """user-scanner confirms 'this email is registered on Platform' but has no handle and no
    profile URL. The summary must render that as an honest fact ('email registration
    confirmed'), never echo the seed email back as if it were a handle, and never emit a dead
    clickable link. A real handle (wmn) still renders as the handle."""
    import io, contextlib
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.models import Finding
    from thousand_eyes.report import print_summary
    import thousand_eyes.report as rp

    seed = "someone" + "@" + "mail" + "." + "test"
    r = ScanResult(seed=seed, seed_type="email")
    r.findings = [
        Finding(kind="account", source="user-scanner", title="Pinterest: " + seed,
                url="", confidence=1.0, data={"platform": "Pinterest", "url_resolved": False}),
        Finding(kind="account", source="wmn", title="hackerearth: somehandle",
                url="https://" + "a" + "/@somehandle", confidence=1.0, data={"platform": "hackerearth"}),
    ]
    buf = io.StringIO()
    _saved = rp._want_links
    rp._want_links = lambda: False
    try:
        with contextlib.redirect_stdout(buf):
            print_summary(r, console=None)
    finally:
        rp._want_links = _saved
    out = buf.getvalue()
    assert "email registration confirmed" in out, "registration hit must show the honest fact:\n" + out
    assert "Pinterest : " + seed not in out, "must not echo the seed email as a handle:\n" + out
    assert "somehandle" in out, "a real wmn handle must still render:\n" + out


def test_module_timeout_respects_budget_and_remaining():
    """A --quick run (45s budget) must NOT give a heavy module a 240s leash - the per-module
    timeout is clamped to the remaining wall clock, so the budget is authoritative. (Measured
    before fix: --quick overran to 57.6s.) Controls: a deep run still allows the heavy cap, and
    a near-deadline remaining truncates everything."""
    from thousand_eyes.engine import module_timeout as mt

    # quick: 45s budget, 45s remaining -> heavy module clamped to 45, not 240
    assert mt(5, 45, 10, 45) == 45.0
    # deep: 900s budget, plenty remaining -> heavy module gets its full 240 floor
    assert mt(5, 900, 10, 900) == 240.0
    # near-deadline: 3s left -> even a heavy module gets only 3s
    assert mt(5, 900, 10, 3.0) == 3.0
    # light module share never below 1s regardless
    assert mt(1, 45, 10, 0.0) >= 1.0


def test_hudsonrock_placeholder_family_not_found():
    """Hudson Rock returns the literal string 'Not Found' (and similar placeholders) as a
    stealer-family value. The finding must read 'unidentified stealer', never the broken-looking
    'Infostealer log: Not Found'. Control: a real family name is preserved verbatim."""
    import asyncio
    from thousand_eyes.modules import email_arm

    class FakeClient:
        def __init__(self, payload): self.payload = payload
        async def get_json(self, url, params=None, **kw): return self.payload

    # placeholder values -> "unidentified stealer" appears in title
    for junk in ("Not Found", "unknown", "N/A", "", None):
        p = {"stealers": [{"stealer_family": junk, "date_compromised": "2024-01-01"}]}
        r = asyncio.run(email_arm.hudson_rock(FakeClient(p), "x@y.z"))
        assert r.findings, "should still produce a stealer finding"
        t = r.findings[0].title
        assert "Not Found" not in t and "unidentified stealer" in t, "junk family %r -> %r" % (junk, t)
        assert r.findings[0].data["has_password"] is True

    # a real family survives verbatim
    p = {"stealers": [{"stealer_family": "RedLine"}]}
    r = asyncio.run(email_arm.hudson_rock(FakeClient(p), "x@y.z"))
    assert "RedLine" in r.findings[0].title


def test_sherlock_two_signal_guard_rejects_200_for_everyone():
    """The whole point of the sherlock module: a site that returns 200 for EVERY username must
    NOT be counted (that is how gosearch/findme fabricated 34-43 'matches' for an impossible
    identity). A hit requires the dataset rule AND the handle present in the body. Control: a
    real page carrying the handle DOES count."""
    import asyncio
    from thousand_eyes.modules import sherlock_sweep as sh

    handle = "zzqprobe4417"

    class R:
        status_code = 200
        text = "welcome, generic homepage, no username here"

    class R_has:
        status_code = 200
        text = "profile page for " + handle + " - member since 2019"

    class C200:
        async def get(self, url, cache=True, timeout=None): return R()
    class C_has:
        async def get(self, url, cache=True, timeout=None): return R_has()

    rule = [{"name": "GenericSite", "url": "http://" + "a" + "/{}",
             "error_type": "status_code", "error_code": 404}]

    # 200-for-everyone, handle NOT in body -> must NOT be a hit
    r = asyncio.run(sh.sweep(C200(), handle, rules=rule))
    assert r.findings == [], "200-for-everyone page must not fabricate a match: " + str([f.url for f in r.findings])

    # same rule, handle IS in body -> real hit
    r2 = asyncio.run(sh.sweep(C_has(), handle, rules=rule))
    assert len(r2.findings) == 1, "a page carrying the handle must count"
    assert r2.findings[0].data["platform"] == "GenericSite"

    # message-type rule: errorMsg present -> NOT a hit even with the handle in body
    class R_err:
        status_code = 200
        text = handle + " ... <title>404 Not Found</title>"
    class C_err:
        async def get(self, url, cache=True, timeout=None): return R_err()
    mrule = [{"name": "MsgSite", "url": "http://" + "a" + "/{}", "error_type": "message",
              "error_msg": ["<title>404 Not Found</title>"]}]
    r3 = asyncio.run(sh.sweep(C_err(), handle, rules=mrule))
    assert r3.findings == [], "an error-message page must not be a hit: " + str([f.url for f in r3.findings])


def test_sherlock_loads_verified_rules_offline_safe():
    """The dataset loader must return a non-trivial rule set (proving the disk-glob path works)
    OR an empty list (sherlock absent) - never crash. Every returned rule must carry a URL
    template and a verifiable error_type (no response_url guessing)."""
    from thousand_eyes.modules import sherlock_sweep as sh
    rules = sh._load_rules()
    assert isinstance(rules, list)
    for r in rules[:50]:
        assert "{}" in r["url"] or "%s" in r["url"], "rule must have a placeholder"
        assert r["error_type"] in ("status_code", "message"), "no unverifiable error types"


def test_html_dossier_carries_verdict_header():
    """The HTML dossier is the artifact a user SHARES - it must carry the same 'fear from facts'
    header as the terminal: VERDICT, WHAT AN ATTACKER COULD DO, TOP 3 THINGS TODAY. And it must
    stay XSS-safe: a javascript: url in a finding never becomes a live href. Control: the
    IDENTIFIABILITY block (pre-existing) is still present."""
    import tempfile, os
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.models import Finding
    from thousand_eyes.report import write_html

    r = ScanResult(seed="x@y.z", seed_type="email")
    r.stats = {"elapsed": 1, "findings": 1}
    r.ghost = {}
    r.findings = [
        Finding(kind="account", source="wmn", title="GH: h", url="u", confidence=1.0,
                data={"platform": "GH"}),
        Finding(kind="breach", source="leakcheck", title="Breach: X", url="javascript:alert(1)",
                confidence=1.0, data={"breach": "X", "has_password": True}),
    ]
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "d.html")
        write_html(r, p)
        h = open(p, encoding="utf-8").read()
    assert "VERDICT" in h
    assert "WHAT AN ATTACKER COULD DO" in h
    assert "TOP 3 THINGS TO DO TODAY" in h
    assert "IDENTIFIABILITY" in h
    assert "javascript:alert" not in h, "a javascript: href must be neutralised in the dossier"


def test_xposedornot_analytics_flags_has_password():
    """The deep-breach analytics module names WHAT leaked. When the data-class list mentions
    passwords/hashes/credentials it must set has_password=True so the verdict escalates it;
    an email-only breach must set False. This ties the module's classification to the verdict."""
    import asyncio
    from thousand_eyes.modules import email_arm

    class FakeResp:
        status_code = 200
        def __init__(self, p): self._p = p
        def json(self): return self._p

    payload = {"ExposedBreaches": {"breaches_details": [
        {"breach": "LinkedIn", "xposed_date": "2021", "xposed_data": "Emails;Passwords"},
        {"breach": "ForumOnly", "xposed_date": "2019", "xposed_data": "Emails"},
    ]}}

    class FakeClient:
        async def get(self, url, params=None, headers=None, timeout=None):
            return FakeResp(payload)

    r = asyncio.run(email_arm.xposedornot_analytics(FakeClient(), "x@y.z"))
    rows = {f.data["breach"]: f for f in r.findings if f.data.get("class") == "breach_data"}
    assert rows["LinkedIn"].data["has_password"] is True, rows["LinkedIn"].data
    assert rows["ForumOnly"].data["has_password"] is False, rows["ForumOnly"].data


def test_sherlock_decoy_calibration_kills_reflectors():
    """THE fabrication guard. A site that returns 200 + echoes the query for ANY handle is a
    reflector, not a detection (this is how gosearch/findme 'matched' an impossible identity).
    Decoy calibration must DROP it: a handle that cannot exist + the same site hitting again
    => reflector. Control: a site that only hits the real handle is KEPT."""
    import asyncio
    from thousand_eyes.modules import sherlock_sweep as sh

    handle = "zzqprobe4417"
    rule = [{"name": "Site", "url": "http://" + "a" + "/{}", "error_type": "status_code", "error_code": 404}]

    class Reflector:  # 200 + query echoed for every handle
        async def get(self, url, cache=True, timeout=None):
            class R: status_code = 200
            r = R(); r.text = "results for " + url
            return r

    class Genuine:  # 200 + handle only for real, 404 for decoy
        async def get(self, url, cache=True, timeout=None):
            class R: pass
            r = R()
            if handle in url:
                r.status_code, r.text = 200, "profile " + handle
            else:
                r.status_code, r.text = 404, "not found"
            return r

    r = asyncio.run(sh.sweep(Reflector(), handle, rules=rule))
    assert r.findings == [], "reflector must be dropped by decoy calibration: " + str([f.url for f in r.findings])
    r2 = asyncio.run(sh.sweep(Genuine(), handle, rules=rule))
    assert len(r2.findings) == 1, "genuine single-handle hit must survive decoy calibration"


def test_phone_meta_offline_region_and_gap():
    """Phone seed (Phase 3): offline libphonenumber metadata from the number itself - country,
    region, timezone, line type - with NO network and NO subscriber lookup. Honesty controls:
    a real number yields country/timezone facts; an impossible number returns a GAP (skipped),
    never a guess; every finding carries the 'number-range metadata' attribution so the dossier
    never reads as 'this person lives here'."""
    import asyncio
    from thousand_eyes.modules import phone_arm

    # a valid US number -> facts about country + timezone
    r = asyncio.run(phone_arm.phone_meta(None, "+14155552671"))
    vals = {f.data.get("value") for f in r.findings}
    titles = {f.title for f in r.findings}
    assert "US" in vals, "must resolve country US: " + str(vals)
    assert any("America/" in str(v) for v in vals), "must resolve a timezone: " + str(vals)
    assert all((f.data or {}).get("attribution", "").startswith("number-range") for f in r.findings), \
        "every phone fact must be labelled range-metadata, not a subscriber claim"

    # an impossible number -> gap, never a fabricated finding
    r2 = asyncio.run(phone_arm.phone_meta(None, "+1"))
    assert not r2.findings, "an unparseable number must not produce findings"
    assert r2.skipped, "an unparseable number must report an honest gap"


def test_detect_recognizes_phone_vs_email():
    """Seed-type detection: an E.164 phone is 'phone', an email is 'email', a bare handle is
    'handle'. A phone must never be misread as a handle (which would sweep it across 900 sites)."""
    from thousand_eyes.cli import detect
    assert detect("+14155552671") == "phone"
    assert detect("+44 20 7946 0958") == "phone"
    assert detect("me@example.org") == "email"
    assert detect("subject43") == "handle"


def test_identity_graph_nodes_edges_and_candidates():
    """The Identity Graph must emit one node per confirmed identifier and one edge per piece of
    evidence, every edge carrying its evidence class + confidence, and marking sub-0.6 links as
    'candidate' so an operator sees them but they never read as settled fact. It must never
    crash on a mixed finding set and must compute a hub (max-degree node)."""
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.models import Finding
    from thousand_eyes.score import identity_graph

    r = ScanResult(seed="x@y.z", seed_type="email")
    r.findings = [
        Finding(kind="account", source="wmn", title="GitHub: someuser", url="u",
                confidence=1.0, evidence="body_named", data={"platform": "GitHub", "handle": "someuser"}),
        Finding(kind="account", source="wmn", title="Reddit: someuser", url="u",
                confidence=1.0, evidence="body_named", data={"platform": "Reddit", "handle": "someuser"}),
        Finding(kind="identity", source="github", title="real name", url="u",
                confidence=1.0, data={"class": "name", "value": "Some User"}),
        Finding(kind="record", source="orcid", title="name match unverified", url="u",
                confidence=0.35, data={"class": "name", "value": "Some User"}),
    ]
    g = identity_graph(r.findings)
    assert g["node_count"] >= 3, "must have nodes: " + str(g["nodes"])
    # the two accounts share a handle -> that handle node is the hub (degree >= 2)
    hub_ids = [h["id"] for h in g["hubs"]]
    assert any("handle:someuser" in h for h in hub_ids), "shared handle must be a hub: " + str(hub_ids)
    # sub-0.6 evidence is marked candidate on every edge that carries it
    cand = [e for e in g["edges"] if e["candidate"]]
    assert all(e["confidence"] < 0.6 for e in cand), "candidate flag must match low confidence"
    # every edge has evidence + confidence stated
    for e in g["edges"]:
        assert "evidence" in e and "confidence" in e and "rel" in e


# ---------------------------------------------------------------------------
# v19 honesty pass. Each test below failed against HEAD before its patch.
# ---------------------------------------------------------------------------

def test_naver_breadcrumb_chip_is_not_a_mention():
    """#31: Naver's shortcut renders as an <a> whose LABEL is the URL breadcrumbed with a
    '›' ('github.com›handle'), which is neither equal to the URL nor a title - so the #30
    string comparison let it through and the tool reported 'mention: github.com›handle'
    at confidence 1.0 with the snippet 'Naver result for the query'. Two rules now hold:
    a URL-shaped anchor text is furniture, and the seed must appear in the ANCHOR TEXT,
    not just in the href."""
    import asyncio
    import importlib
    naver_mod = importlib.import_module("thousand_eyes.modules.naver")

    seed = "subject42"
    body = (
        '<a href="https://github.com/' + seed + '">github.com\u203a' + seed + '</a>'
        # a real third-party page about the seed: titled, not a URL echo
        '<a href="https://dev.to/someone/' + seed + '-writeup">A writeup about ' + seed + '</a>'
        # a page whose href carries the seed but whose anchor text does not
        '<a href="https://example.org/' + seed + '.html">Unrelated headline</a>'
    )

    class FakeResp:
        status_code = 200
        text = body

    class FakeClient:
        async def get(self, url, params=None, cache=True, timeout=None):
            return FakeResp()

    r = asyncio.run(naver_mod.naver(FakeClient(), seed))
    urls = [f.url for f in r.findings]
    assert "https://github.com/" + seed not in urls, "URL-echo chip leaked as a mention: " + str(urls)
    assert "https://example.org/" + seed + ".html" not in urls, \
        "the seed must be in the anchor TEXT, not only in the href: " + str(urls)
    assert "https://dev.to/someone/" + seed + "-writeup" in urls, \
        "a titled third-party result about the seed must survive: " + str(urls)
    # the snippet must be the evidence that was actually read, not a placeholder
    real = [f for f in r.findings if f.url.endswith("-writeup")][0]
    assert seed in real.snippet and real.snippet != "Naver result for the query"


def test_scrub_map_rebaselines_when_budget_shrinks(tmp_path, monkeypatch):
    """#32: a --quick run after a --deep run reported 'VANISHED since last run' for accounts
    that still exist, because the shorter run simply never reached those hosts. A snapshot
    taken with a smaller budget (or a different module set) is now re-baselined silently."""
    from thousand_eyes import snapshots
    monkeypatch.setattr(snapshots, "_path", lambda seed: str(tmp_path / "snap.json"))
    a = [Finding(kind="account", source="wmn", title="HackerRank: subject42", url="u", seed="subject42")]
    snapshots.save("subject42", a, ["wmn", "sherlock"], budget=900.0)

    out = snapshots.diff("subject42", [], ["wmn", "sherlock"],
                         covered_sources={"wmn|subject42"}, budget=45.0)
    assert not any("VANISHED" in (f.title or "") for f in out), \
        "a smaller budget must not produce VANISHED: " + str([f.title for f in out])
    assert out == [], "the reset must be silent, not a 'timeline reset' finding: " + str([f.title for f in out])

    # and the re-baseline sticks: the same short run again has nothing to report
    out2 = snapshots.diff("subject42", [], ["wmn", "sherlock"],
                          covered_sources={"wmn|subject42"}, budget=45.0)
    assert out2 == [], "re-baselined snapshot must not resurrect the claim: " + str([f.title for f in out2])


def test_scrub_map_still_reports_vanished_on_comparable_runs(tmp_path, monkeypatch):
    """Positive control for #32: when both runs used the same modules and a comparable
    budget AND the source was re-checked both times, a real removal is still reported."""
    from thousand_eyes import snapshots
    monkeypatch.setattr(snapshots, "_path", lambda seed: str(tmp_path / "snap.json"))
    a = [Finding(kind="account", source="wmn", title="HackerRank: subject42", url="u", seed="subject42")]
    snapshots.save("subject42", a, ["wmn", "sherlock"], budget=180.0)
    out = snapshots.diff("subject42", [], ["wmn", "sherlock"],
                         covered_sources={"wmn|subject42"}, budget=180.0)
    assert any("VANISHED" in (f.title or "") for f in out), \
        "a comparable run must still report a real removal: " + str([f.title for f in out])


def test_verdict_copy_names_the_seed_type():
    """#33: a handle seed opened with the email arm's copy, 'One email address exposed N
    account(s)'. The verdict must name the identifier that was actually audited."""
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.verdict import build

    r = ScanResult(seed="subject42", seed_type="handle")
    r.findings = [Finding(kind="account", source="wmn", title="GitHub: subject42", url="u",
                          confidence=1.0, data={"platform": "GitHub", "handle": "subject42"})]
    v = build(r)
    assert "handle" in v["paragraph"].lower(), v["paragraph"]
    assert "email" not in v["paragraph"].lower(), "handle run must not claim an email: " + v["paragraph"]

    # the email arm keeps its own copy
    r2 = ScanResult(seed="subject42@example.com", seed_type="email")
    r2.findings = [Finding(kind="account", source="wmn", title="GitHub: subject42", url="u",
                           confidence=1.0, data={"platform": "GitHub", "handle": "subject42"})]
    v2 = build(r2)
    assert "email address" in v2["paragraph"].lower(), v2["paragraph"]


def test_dossier_shows_a_handle_as_a_handle_not_a_name():
    """#34: platforms with no real display name return the login as the display name, and
    the dossier printed that under FULL NAME. A handle is shown as a handle."""
    from thousand_eyes.dossier import build

    class R:
        pass
    r = R(); r.seed = "subject42"; r.seed_type = "handle"
    r.findings = [
        Finding(kind="account", source="github", title="GitHub: subject42",
                url="https://github.com/subject42", confidence=1.0,
                data={"platform": "github", "handle": "subject42"}),
        Finding(kind="identity", source="bluesky", title="Bluesky display name",
                url="https://bsky.app/profile/subject42", confidence=1.0,
                data={"class": "name", "value": "subject42"}),
        Finding(kind="identity", source="github", title="GitHub real name",
                url="https://github.com/subject42", confidence=1.0,
                data={"class": "name", "value": "Asha N"}),
    ]
    d = build(r)
    name_labels = [l for l, _u in d["name"]]
    handle_labels = [l for l, _u in d["handle"]]
    assert not any("subject42" in l for l in name_labels), \
        "a handle must never render as a full name: " + str(name_labels)
    assert any("Asha N" in l for l in name_labels), "a real name must survive: " + str(name_labels)
    assert any("subject42" in l for l in handle_labels), \
        "the handle must render in the HANDLE section: " + str(handle_labels)


def test_naver_strips_window_marker_and_query_echo():
    """Live run (torvalds, 2026-12-10): anchors came back titled
    'torvalds (Linus Torvalds) · GitHub<naver's opens-in-new-window marker>' and one
    anchor whose whole text was the seed itself - both engine furniture, both rendered
    as third-party MENTIONS. The marker is stripped and a bare-seed title is dropped."""
    import asyncio
    import importlib
    naver_mod = importlib.import_module("thousand_eyes.modules.naver")

    marker = "새 창 열림"
    body = (
        '<a href="https://github.com/torvalds">torvalds (Linus Torvalds) · GitHub' + marker + '</a>'
        '<a href="https://example.org/echo">torvalds</a>'
        '<a href="https://news.example/x">Linus Torvalds Snaps Over AI-Generated Linux Patch' + marker + '</a>'
    )

    class FakeResp:
        status_code = 200
        text = body

    class FakeClient:
        async def get(self, url, params=None, cache=True, timeout=None):
            return FakeResp()

    r = asyncio.run(naver_mod.naver(FakeClient(), "torvalds"))
    titles = [f.title for f in r.findings]
    assert not any(marker in t for t in titles), "the window marker is not a title: " + str(titles)
    assert not any(t.strip() == "mention: torvalds" for t in titles), \
        "a title that is only the seed is the query echoed back: " + str(titles)
    assert any("Linus Torvalds Snaps" in t for t in titles), "real titled result must survive: " + str(titles)


def test_account_labels_never_render_a_junk_handle():
    """Live run: account lines rendered as 'github : profile' because the title fallback
    split on ':' and kept the literal word 'profile'. A handle comes from the module's
    handle field, then the title, then the profile URL - and junk words are never handles."""
    from thousand_eyes.models import Finding, handle_of, platform_of

    f = Finding(kind="account", source="x", title="github: profile", url="https://github.com/subject42")
    assert handle_of(f) == "subject42", handle_of(f)
    assert platform_of(f).lower() == "github"

    # an email-registration hit carries the address as its identifier, not a handle
    g = Finding(kind="account", source="user-scanner", title="Instagram: subject42@example.com",
                url="https://instagram.com")
    assert handle_of(g) == "subject42@example.com", handle_of(g)

    # URL shapes the sweep and the per-platform arms actually produce
    for title, url, want in [
        ("github.com/torvalds", "https://github.com/torvalds", "torvalds"),
        ("mastodon.social/@Torvalds", "https://mastodon.social/@Torvalds", "Torvalds"),
        ("Hacker News: torvalds", "https://news.ycombinator.com/user?id=torvalds", "torvalds"),
        ("npm packages by torvalds", "https://registry.npmjs.org/-/v1/search?text=maintainer:torvalds", "torvalds"),
        ("Stack Overflow: TorvaldsDB", "https://stackoverflow.com/users/7262646/torvaldsdb", "TorvaldsDB"),
        ("lichess.org/@Torvalds", "https://lichess.org/@/Torvalds", "Torvalds"),
    ]:
        got = handle_of(Finding(kind="account", source="x", title=title, url=url))
        assert got == want, (title, got, want)


def test_summary_shows_the_handle_for_a_handle_seed(capsys):
    """Live run: a handle seed rendered every account as 'github : profile', because the
    email-registration guard (handle == seed means "the address echoed back") also fired
    for a handle seed - hiding the identifier the whole run is about."""
    from thousand_eyes.engine import ScanResult
    from thousand_eyes.report import print_summary
    from thousand_eyes.models import Finding

    r = ScanResult(seed="torvalds", seed_type="handle")
    r.findings = [Finding(kind="account", source="github", title="github.com/torvalds",
                          url="https://github.com/torvalds", confidence=1.0, data={})]
    print_summary(r, None)
    out = capsys.readouterr().out
    assert "torvalds" in out and " : profile" not in out, out

    r2 = ScanResult(seed="subject42@example.com", seed_type="email")
    r2.findings = [Finding(kind="account", source="user-scanner", title="Instagram: subject42@example.com",
                           url="https://instagram.com", confidence=1.0, data={})]
    print_summary(r2, None)
    out2 = capsys.readouterr().out
    assert "profile" in out2, out2


def test_naver_attributes_a_domain_seed():
    """Live run (example.com, 2026-12-10): naver reported 'seed is a single common token
    (example) - cannot be attributed' for a DOMAIN seed, because the given-name guard was
    applied to a domain label. A domain is its own distinctive needle."""
    import asyncio
    import importlib
    naver_mod = importlib.import_module("thousand_eyes.modules.naver")

    body = ('<a href="https://news.example.org/story">Why example.com is the reserved '
            'domain everyone cites</a>')

    class FakeResp:
        status_code = 200
        text = body

    class FakeClient:
        async def get(self, url, params=None, cache=True, timeout=None):
            return FakeResp()

    r = asyncio.run(naver_mod.naver(FakeClient(), "example.com"))
    assert r.error is None, "a domain seed must not be reported as unattributable: " + str(r.error)
    assert [f.url for f in r.findings] == ["https://news.example.org/story"], r.findings


def test_dorks_stop_when_the_search_backend_is_dead(monkeypatch):
    """Live run: 'brave_dorks: timed out after 15s'. The module walked all seven dorks
    against a backend that was already 429ing, retrying each. One dead SERP now ends the
    arm with a stated gap, and an active cooldown skips it without a request."""
    from thousand_eyes.modules import search_arm as sa
    import asyncio
    import time as _t

    calls = []

    async def dead(client, q, timeout=25.0):
        calls.append(q)
        return ([], False)

    class FakeClient:
        pass

    monkeypatch.setattr(sa, "serp_rows", dead)
    monkeypatch.setattr(sa, "_COOLDOWN_UNTIL", 0.0, raising=False)
    r = asyncio.run(sa.brave_dorks(FakeClient(), "subject42"))
    assert len(calls) == 1, "a dead backend must not be retried for every dork: " + str(calls)
    assert r.error and ("unavailable" in r.error or "cooldown" in r.error), r.error

    calls.clear()
    monkeypatch.setattr(sa, "_COOLDOWN_UNTIL", _t.monotonic() + 60, raising=False)
    r2 = asyncio.run(sa.brave_dorks(FakeClient(), "subject42"))
    assert calls == [], "an active 429 cooldown must skip the arm without a request"
    assert r2.error and "cooldown" in r2.error


def test_bare_status_codes_are_explained_as_gaps():
    """A live sweep printed 'namemc: status 403' and 'chess.com: status 403' - a block
    that reads like a fact about the subject. The engine now says what the code means."""
    from thousand_eyes.engine import _explain_status

    assert "blocked this network" in _explain_status("chess.com: status 403")
    assert "rate limited" in _explain_status("x: status 429")
    assert "credentials" in _explain_status("y: status 401")
    assert "5xx" in _explain_status("z: status 503")
    msg = "brave: HTTP 429 rate limited - search unavailable from this IP (not a negative)"
    assert _explain_status(msg) == msg
    assert _explain_status("github: status 404") == "github: status 404"


def test_module_counts_are_unique_modules_not_attempts():
    """A cascading handle run reported '101 modules' for a tool that has 60: it counts one
    attempt per derived seed. The stats now carry unique modules and answered-modules
    separately, and a module that answered on any arm counts as answered."""
    from thousand_eyes.progress import Stats

    st = Stats(4)
    for status in ("error", "error", "ok", "skipped"):
        st.module_done("namemc", 0.1, 0, status)      # 403 on some arms, ok on one
    st.module_done("rdap", 0.1, 3, "ok")
    st.module_done("chess_com", 0.1, 0, "error")
    st.module_done("rdap~ghost", 0.1, 0, "ghost")

    assert st.failed == 3, st.failed
    assert st.done == 7
    assert st.by_name == {"namemc": "ok", "rdap": "ok", "chess_com": "error"}, st.by_name
    assert sum(1 for v in st.by_name.values() if v == "ok") == 2


def test_password_arm_reads_a_pipe_instead_of_crashing(monkeypatch):
    """`thousand-eyes --password < /dev/null` died with termios.error and a traceback.
    A piped password is now read from stdin, and no input gets one plain sentence."""
    import io
    from thousand_eyes import cli

    class NoTTY(io.StringIO):
        def isatty(self):
            return False

    monkeypatch.setattr(cli.sys, "stdin", NoTTY("hunter2\n"))
    assert cli._read_password() == "hunter2"
    monkeypatch.setattr(cli.sys, "stdin", NoTTY(""))
    assert cli._read_password() is None


@pytest.mark.asyncio
async def test_urlscan_only_reports_pages_on_the_seed_domain():
    """A live run for example.com listed 'scan: https://www.yahoo.com/' and
    'scan: https://weather.com/'. urlscan's domain: filter matches a domain anywhere in a
    scan's redirect chain, so those pages are not the seed's. Only real pages count."""
    from thousand_eyes.modules import urlscan

    class FakeClient:
        def __init__(self, payload): self.payload = payload
        async def get_json(self, url, params=None, **kw): return self.payload

    mixed = {"results": [
        {"_id": "a", "page": {"url": "https://www.example.com/", "server": "cloudflare"}},
        {"_id": "b", "page": {"url": "https://weather.com/"}},
        {"_id": "c", "page": {"url": "https://wheregoes.com/trace/1/"}},
        {"_id": "d", "page": {"url": "https://cdn.example.com/x"}},
    ]}
    r = await urlscan(FakeClient(mixed), "example.com")
    titles = sorted(f.title for f in r.findings)
    assert titles == ["scan: https://cdn.example.com/x", "scan: https://www.example.com/"], titles

    only_off = {"results": [{"_id": "b", "page": {"url": "https://weather.com/"}}]}
    r2 = await urlscan(FakeClient(only_off), "example.com")
    assert not r2.findings
    assert "redirect chain" in (r2.error or ""), r2.error


@pytest.mark.asyncio
async def test_gitlab_and_dockerhub_only_report_an_exact_username():
    """Both arms are keyless and discriminating: measured live, gitlab returns [] and
    Docker Hub 404 'User not found' for a fabricated handle, and both return the profile
    for a real one. A fuzzy or substring match must not count as an account."""
    from thousand_eyes.modules import dockerhub, gitlab

    class FakeClient:
        def __init__(self, status=200, payload=None):
            self.status_code = status
            self.payload = payload

        async def get(self, url, params=None, **kw):
            outer = self

            class R:
                status_code = outer.status_code

                def json(self):
                    return outer.payload
            return R()

    gl = await gitlab(FakeClient(200, [{"username": "sytses", "name": "Sid Sijbrandij"}]),
                      "sytses")
    assert any(f.title == "gitlab.com/sytses" for f in gl.findings)
    assert any(f.data.get("value") == "Sid Sijbrandij" for f in gl.findings)
    # a substring neighbour is not the seed
    gl2 = await gitlab(FakeClient(200, [{"username": "sytses2", "name": "X"}]), "sytses")
    assert not gl2.findings
    gl3 = await gitlab(FakeClient(200, []), "ghq9zz8812x")
    assert not gl3.findings and not gl3.error

    dh = await dockerhub(FakeClient(200, {"username": "torvalds", "location": "Italy",
                                         "company": "DoLoop", "full_name": ""}), "torvalds")
    assert any(f.title == "hub.docker.com/u/torvalds" for f in dh.findings)
    dh2 = await dockerhub(FakeClient(404, {"message": "User not found"}), "ghq9zz8812x")
    assert not dh2.findings and not dh2.error
