"""Impact lines exist only for evidence that already printed."""
from thousand_eyes.identity.claim import Proof
from thousand_eyes.identity.ledger import ProofLedger
from thousand_eyes.dossier_model import Dossier


def _p(source, url, evidence="email_keyed"):
    return Proof(source=source, url=url, snippet="n", evidence=evidence)


def test_a_plain_address_with_no_other_evidence_gets_no_impact_section():
    led = ProofLedger()
    d = Dossier.from_ledger(led, seed_email="someone@example.com")
    assert [s.number for s in d.sections] == []


def test_impact_is_ranked_and_each_line_comes_from_a_printed_fact():
    led = ProofLedger()
    for i in range(4):
        led.add("account", "site%d" % i, _p("user_scanner", "", ))
    led.add("occupation", "Analyst", _p("github", "https://github.com/x"))
    led.add("country", "India", _p("github", "https://github.com/x"))
    d = Dossier.from_ledger(led, seed_email="someone@example.com")
    impact = [s for s in d.sections if s.number == 13][0]
    texts = [ln.text for ln in impact.lines]
    # reset targets outrank the city, and the city line exists only because country printed
    assert texts[0].startswith("4 accounts answer a password reset")
    assert any("City or country is public" in t for t in texts)
    assert not any("breach" in t.lower() for t in texts), "no breach line without breach data"
    assert not any("repository" in t.lower() or "commit" in t.lower() for t in texts), \
        "impact must not assume the subject has code"


def test_impact_lines_never_advise():
    led = ProofLedger()
    led.add("occupation", "Analyst", _p("github", "https://github.com/x"))
    d = Dossier.from_ledger(led, seed_email="someone@example.com")
    impact = [s for s in d.sections if s.number == 13][0]
    for ln in impact.lines:
        low = ln.text.lower()
        for word in ("should", "must", "recommend", "risk", "advise", "consider", "careful"):
            assert word not in low
