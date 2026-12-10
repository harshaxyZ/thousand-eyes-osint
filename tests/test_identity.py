"""The proof engine's own tests. These are the rules the dossier cannot break."""

from thousand_eyes.identity import Lead, LeadGraph, Proof, ProofLedger
from thousand_eyes.identity.fields import min_confidence, prints


def _p(source, url, snippet="", evidence="body_named"):
    return Proof(source=source, url=url, snippet=snippet, evidence=evidence)


def test_one_source_is_a_lead_and_never_proof():
    led = ProofLedger()
    c = led.add("full_name", "Asha N", _p("github", "https://github.com/asha", "name=Asha N"))
    assert c is not None and not c.proved
    assert led.winner("full_name") is None
    assert led.stats()["leads"] == 1 and led.stats()["proved"] == 0


def test_the_same_site_twice_is_still_one_observation():
    """Independence is per site, not per call: quoting one API twice proves nothing."""
    led = ProofLedger()
    led.add("full_name", "Asha N", _p("github", "https://github.com/asha", "name=Asha N"))
    led.add("full_name", "Asha N", _p("github2", "https://www.github.com/asha", "Asha N"))
    assert led.winner("full_name") is None, "same host must not count twice"
    assert led.stats()["leads"] == 1


def test_two_independent_sites_prove_a_claim():
    led = ProofLedger()
    led.add("full_name", "Asha N", _p("github", "https://github.com/asha", "name=Asha N"))
    led.add("full_name", "Asha N", _p("gravatar", "https://gravatar.com/asha", "display=Asha N"))
    w = led.winner("full_name")
    assert w is not None and w.proved and w.n_sources == 2
    assert w.confidence >= 0.6
    assert set(w.urls()) == {"https://github.com/asha", "https://gravatar.com/asha"}


def test_a_handle_reuse_cluster_can_never_fill_an_identity_field():
    """Five platforms sharing one handle is ONE class of evidence, not an identity."""
    led = ProofLedger()
    for host in ("a.example", "b.example", "c.example", "d.example", "e.example"):
        led.add("full_name", "Asha N", _p("wmn", "https://" + host + "/asha", "handle", "handle_only"))
    w = led.winner("full_name")
    assert w is not None and w.proved
    assert w.confidence <= 0.35
    assert not prints("full_name", w)


def test_an_account_line_only_needs_proof():
    led = ProofLedger()
    led.add("account", "github.com/asha", _p("github", "https://github.com/asha", "login=asha",
                                             "handle_only"))
    led.add("account", "github.com/asha", _p("keybase", "https://keybase.io/asha", "proof",
                                             "bio_link"))
    assert prints("account", led.winner("account"))


def test_two_proved_values_with_equal_support_print_neither():
    """A tie is not a decision. Printing the louder guess is how a dossier lies."""
    led = ProofLedger()
    for host in ("a.example", "b.example"):
        led.add("city", "Bengaluru", _p("x", "https://" + host + "/1"))
    for host in ("c.example", "d.example"):
        led.add("city", "Mumbai", _p("y", "https://" + host + "/2"))
    assert led.winner("city") is None
    assert "city" in led.stats()["conflicts"]


def test_more_support_wins_a_conflict():
    led = ProofLedger()
    for host in ("a.example", "b.example", "e.example"):
        led.add("city", "Bengaluru", _p("x", "https://" + host + "/1"))
    for host in ("c.example", "d.example"):
        led.add("city", "Mumbai", _p("y", "https://" + host + "/2"))
    w = led.winner("city")
    assert w is not None and w.value == "Bengaluru"


def test_confidence_rises_with_independent_support_but_respects_the_class():
    led = ProofLedger()
    for host in ("a.example", "b.example", "c.example"):
        led.add("occupation", "Engineer", _p("x", "https://" + host + "/o"))
    w = led.winner("occupation")
    assert w.confidence == 0.8, w.confidence
    assert min_confidence("occupation") == 0.6


def test_graph_spreads_only_from_confirmed_leads_and_stays_bounded():
    g = LeadGraph(max_nodes=6, max_depth=2, fanout=3)
    root = g.add(Lead("email", "a@b.co", depth=0, confidence=0.95))
    kids = g.expand(root, [Lead("handle", "asha"), Lead("name", "Asha N"),
                           Lead("phone", "+911234567890"), Lead("extra", "x")])
    assert [k.value for k in kids] == ["asha", "Asha N", "+911234567890"], "fanout cap"
    assert all(k.depth == 1 and k.parent == "email:a@b.co" for k in kids)

    weak = g.add(Lead("handle", "someoneelse", depth=1, confidence=0.3))
    assert g.expand(weak, [Lead("name", "Nobody")]) == []

    deep = g.add(Lead("handle", "d1", depth=2, confidence=0.9))
    assert g.expand(deep, [Lead("name", "too deep")]) == []

    for i in range(10):
        g.add(Lead("account", "site" + str(i), depth=1, confidence=0.9))
    assert g.stats()["nodes"] <= 6
    assert g.stats()["capped"] >= 1


def test_graph_dedupes_and_keeps_the_strongest_confidence():
    g = LeadGraph()
    a = g.add(Lead("handle", "Asha", confidence=0.4))
    b = g.add(Lead("handle", "asha ", confidence=0.9))
    assert a is b and b.confidence == 0.9
    assert g.stats()["nodes"] == 1


def test_dossier_prints_only_proved_lines_and_omits_empty_sections():
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    led.add("full_name", "Asha N", _p("github", "https://github.com/asha", "name=Asha N"))
    led.add("full_name", "Asha N", _p("gravatar", "https://gravatar.com/asha", "Asha N"))
    led.add("city", "Bengaluru", _p("one", "https://one.example/x"))

    d = Dossier.from_ledger(led, seed_email="asha@example.com")
    assert [s.number for s in d.sections] == [1], "only the section with a proved line"
    line = d.sections[0].lines[0]
    assert line.text == "Full name: Asha N"
    assert line.proofs == ["https://github.com/asha", "https://gravatar.com/asha"]
    assert d.leads_held == 1
    assert d.counts()["proof_links"] == 2
    assert "not found" not in str(d.to_dict()).lower()
    assert "Bengaluru" not in str(d.to_dict())


def test_dossier_is_empty_not_apologetic_when_nothing_is_proved():
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    led.add("full_name", "Asha N", _p("github", "https://github.com/asha", "name=Asha N"))
    d = Dossier.from_ledger(led, seed_email="asha@example.com")
    assert d.is_empty() and d.sections == [] and d.flat() == []


def test_a_source_keyed_to_the_email_prints_on_its_own_and_says_so():
    """The rule the lead tightened: two independent sources OR one authoritative source
    keyed to the email itself (gravatar by hash, a commit authored by the address, a
    breach naming it). The line must say which, so nobody has to trust a label."""
    led = ProofLedger()
    led.add("full_name", "Harsha N", _p("github_commits", "https://github.com/c/1", "author",
                                        "email_keyed"))
    w = led.winner("full_name")
    assert w is not None and w.proved and w.n_sources == 1
    assert w.confidence >= 0.6 and prints("full_name", w)
    assert w.basis == "from a source tied to this email"

    led2 = ProofLedger()
    led2.add("full_name", "Harsha N", _p("github", "https://github.com/x", "n", "body_named"))
    assert not prints("full_name", led2.winner("full_name"))
    assert led2.winner("full_name") is None


def test_email_keyed_never_lets_a_handle_display_name_through():
    """The exception is for sources keyed to the address, not a back door for handles."""
    led = ProofLedger()
    for host in ("a.example", "b.example", "c.example"):
        led.add("full_name", "Test", _p("wmn", "https://" + host + "/t", "display", "handle_only"))
    w = led.winner("full_name")
    assert w is not None and w.proved and not w.email_keyed
    assert not prints("full_name", w), "handle reuse still cannot fill an identity field"
    assert w.basis == "confirmed by 3 independent sources"


def test_handle_shaped_name_is_rejected_regardless_of_finding_order():
    """github_commits returns the account and the author names in either order. When the
    name came first, 'harshaxyZ' entered the name field, tied with the real name, and the
    tie rule printed neither - a proved name lost to an ordering accident."""
    from thousand_eyes.identity import LeadGraph
    from thousand_eyes.models import Finding, ModuleResult
    from thousand_eyes.workers.base import WorkerContext
    from thousand_eyes.workers.mapping import ingest

    class Ctx:
        def __init__(self):
            self.ledger = ProofLedger()
            self.graph = LeadGraph()

    def run(order):
        ctx = Ctx()
        res = ModuleResult(findings=order)
        ingest(ctx, "a@b.co", "github_commits", res, seed_type="email")
        return ctx

    account = Finding(kind="account", source="github_commits", title="github.com/harshaxyZ",
                      url="https://github.com/harshaxyZ",
                      data={"platform": "github"}, confidence=0.9)
    handle_name = Finding(kind="identity", source="github_commits", title="commit author name",
                          url="https://github.com/search?q=x",
                          data={"value": "harshaxyZ", "class": "name"}, confidence=0.9)
    real_name = Finding(kind="identity", source="github_commits", title="commit author name",
                        url="https://github.com/search?q=x",
                        data={"value": "Harsha N", "class": "name"}, confidence=0.9)

    for order in ([account, handle_name, real_name], [handle_name, real_name, account]):
        ctx = run(order)
        w = ctx.ledger.winner("full_name")
        assert w is not None and w.value == "Harsha N", order
        assert not ctx.ledger.conflict("full_name")


def test_accounts_are_many_lines_not_one_winner():
    """Section 9 is a list: a person has eighteen accounts, not one. Treating 'account' as
    a single-valued field meant a tie printed nothing and the dossier showed one account."""
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    for i, host in enumerate(("a.example", "b.example", "c.example")):
        led.add("account", "site%d asha" % i, _p("user_scanner", "https://" + host + "/x", "",
                                                 "email_keyed"))
    d = Dossier.from_ledger(led, seed_email="asha@example.com")
    accounts = [s for s in d.sections if s.number == 9]
    assert accounts and len(accounts[0].lines) == 3
    assert d.conflicts == [], "many-valued fields are not conflicts"


def test_conflicts_count_agrees_between_the_ledger_and_the_dossier():
    """counts.conflicts said 0 while meta.ledger.conflicts said ['account'] - two sources of
    truth for one fact. A many-valued field is not a conflict, in both places."""
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    led.add("account", "Canva", _p("user_scanner", "", "", "email_keyed"))
    led.add("account", "Figma", _p("user_scanner", "", "", "email_keyed"))
    for host in ("a.example", "b.example"):
        led.add("city", "Bengaluru", _p("x", "https://" + host + "/1"))
    for host in ("c.example", "d.example"):
        led.add("city", "Mumbai", _p("y", "https://" + host + "/2"))

    d = Dossier.from_ledger(led, seed_email="a@b.co")
    assert d.conflicts == ["city"], d.conflicts
    assert led.stats()["conflicts"] == d.conflicts


def test_one_platform_is_one_line_with_the_handle_and_both_proofs():
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    led.add("account", "github", _p("user_scanner", "", "", "email_keyed"))
    led.add("account", "github: harshaxyZ", _p("github_commits", "https://github.com/harshaxyZ",
                                               "", "email_keyed"))
    d = Dossier.from_ledger(led, seed_email="a@b.co")
    accounts = [s for s in d.sections if s.number == 9][0]
    assert [ln.text for ln in accounts.lines] == ["GitHub: harshaxyZ"], accounts.lines
    assert accounts.note == "1 account · 1 with a public profile link", accounts.note


def test_a_dossier_can_be_written_out_as_text_and_json(tmp_path):
    """A 3000-platform run is thousands of lines; the run must be able to write it out."""
    import json

    from thousand_eyes.dossier_model import Dossier, save

    led = ProofLedger()
    led.add("full_name", "Asha N", _p("github", "https://github.com/asha", "n", "email_keyed"))
    d = Dossier.from_ledger(led, seed_email="asha@example.com")
    paths = save(d, str(tmp_path))
    text = open(paths["text"]).read()
    blob = json.load(open(paths["json"]))
    assert "Full name: Asha N" in text and "proof: https://github.com/asha" in text
    assert blob["counts"]["lines"] == 1 and blob["seed_email"] == "asha@example.com"
    assert paths["text"].endswith("thousand-eyes-asha_example.com.txt")


def test_every_section_9_line_carries_the_same_note():
    """A renderer groups footnote text by exact string: a mixed list splits its explanation."""
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    led.add("account", "github: asha", _p("github", "https://github.com/asha", "n", "email_keyed"))
    led.add("account", "Canva", _p("user_scanner", "", "n", "email_keyed"))
    d = Dossier.from_ledger(led, seed_email="asha@example.com")
    sec = [s for s in d.sections if s.number == 9][0]
    assert len(sec.lines) == 2
    assert len({ln.note for ln in sec.lines}) == 1
    assert any("registration check" in ln.text for ln in sec.lines)


def test_history_does_not_say_history_twice_and_a_school_would_land_in_section_6():
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    led.add("history", "github account created 2025-09-27",
            _p("github", "https://github.com/asha", "n", "email_keyed"))
    led.add("education", "RV College of Engineering",
            _p("linkedin", "https://linkedin.com/in/asha", "n", "email_keyed"))
    d = Dossier.from_ledger(led, seed_email="asha@example.com")
    sec11 = [s for s in d.sections if s.number == 11][0]
    assert sec11.lines[0].text == "github account created 2025-09-27"
    sec6 = [s for s in d.sections if s.number == 6][0]
    assert "School / university: RV College of Engineering" in [ln.text for ln in sec6.lines]


def test_a_profile_at_the_handle_is_a_lead_until_the_page_points_back_at_him():
    """His own correction: he had no account on four of the six sites that answered."""
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    led.add("account", "Snapchat: harshaxyZ",
            _p("wmn", "https://www.snapchat.com/@harshaxyZ", "n", "profile_page"))
    d = Dossier.from_ledger(led, seed_email="asha@example.com")
    assert [s.number for s in d.sections] == [], "handle match alone prints nothing"
    assert d.leads_held == 1

    led2 = ProofLedger()
    led2.add("account", "Snapchat: harshaxyZ",
             _p("wmn", "https://www.snapchat.com/@harshaxyZ",
                "tied: the profile names Asha N", "profile_page"))
    d2 = Dossier.from_ledger(led2, seed_email="asha@example.com")
    line = [s for s in d2.sections if s.number == 9][0].lines[0]
    assert line.text == "Snapchat: harshaxyZ"


def test_two_names_for_one_site_become_one_line():
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    led.add("account", "youtube_user: asha",
            _p("wmn", "https://www.youtube.com/user/asha/about",
               "tied: the profile names Asha N", "profile_page"))
    led.add("account", "youtube_user2: asha",
            _p("wmn", "https://www.youtube.com/@asha",
               "tied: the profile names Asha N", "profile_page"))
    d = Dossier.from_ledger(led, seed_email="asha@example.com")
    lines = [ln for s in d.sections if s.number == 9 for ln in s.lines]
    assert [ln.text for ln in lines] == ["YouTube: asha"]
    assert len(lines[0].proofs) == 2


def test_counts_report_only_what_printed():
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    led.add("account", "snapchat: asha",
            _p("wmn", "https://www.snapchat.com/@asha", "n", "profile_page"))
    led.add("full_name", "Asha N", _p("github", "https://github.com/asha", "n", "email_keyed"))
    c = Dossier.from_ledger(led, seed_email="asha@example.com").counts()
    assert c["lines"] == 1 and c["leads_held"] == 1


def test_socials_and_networks_get_their_own_sections():
    from thousand_eyes.dossier_model import Dossier

    led = ProofLedger()
    led.add("social", "snapchat: asha",
            _p("wmn", "https://www.snapchat.com/@asha",
               "tied: the profile prints this address", "profile_page"))
    led.add("network", "linkedin: asha",
            _p("dorks", "https://www.linkedin.com/in/asha", "n", "body_named"))
    led.add("network", "linkedin: asha",
            _p("wikidata", "https://www.wikidata.org/wiki/Q1", "n", "record"))
    led.add("account", "canva: asha",
            _p("user_scanner", "", "n", "email_keyed"))
    led.add("social", "Instagram", _p("user_scanner", "", "n", "email_keyed"))
    d = Dossier.from_ledger(led, seed_email="asha@example.com")
    got = {s.number: [ln.text for ln in s.lines] for s in d.sections}
    assert got[7] == ["Snapchat: asha"]
    assert got[8] == ["LinkedIn: asha"]
    # a registration with no URL is not a social account you can open: it goes with the
    # other registrations, where the section note explains them
    assert sorted(got[9]) == [
        "Canva: asha - an account is registered with this address (registration check,"
        " no public page)",
        "Instagram - an account is registered with this address (registration check,"
        " no public page)"]
