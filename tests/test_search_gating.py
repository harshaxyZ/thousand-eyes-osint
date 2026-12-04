"""Regression tests for the search-arm honesty fixes (phase 4).

Three defects fixed this cycle, each with a control:
  1. brave_dorks collected result URLs with no seed mention (engine furniture
     like status.brave.app rendered as "dork hit"). Fix: relevance gate.
  2. Card dorks must only count Luhn-valid numbers. Fix: _luhn gate.
  3. Candidate accounts must dedup and extract the handle from the title.
"""

import asyncio


def test_dork_relevance_gate_drops_furniture():
    """A dork 'hit' is only a mention if the result itself carries the seed.
    Engine furniture (the engine's own status pages, unrelated hosts) must not
    render as a dork hit. Control: a result that DOES carry the seed survives."""
    from thousand_eyes.modules import search_arm as sa

    seed = "subject12345"

    class FakeClient:
        async def get(self, url, params=None, cache=True, timeout=None):
            class R:
                status_code = 200
                text = ""
            return R()

    async def fake_serp(client, q, timeout=25.0):
        # two rows: furniture (no seed) + a genuine mention
        return ([("https://status.example.org/incident", "Brave status page", "Brave status incident"),
                 ("https://pastebin.com/xyz123", seed + " dump", seed + " dump pastebin")], True)

    orig = sa.serp_rows
    sa.serp_rows = fake_serp
    try:
        r = asyncio.run(sa.brave_dorks(FakeClient(), seed))
    finally:
        sa.serp_rows = orig
    urls = [f.url for f in r.findings]
    assert "https://status.example.org/incident" not in urls, \
        "furniture without the seed must not be a dork hit: " + str(urls)
    assert "https://pastebin.com/xyz123" in urls, \
        "a seed-carrying result must survive the gate: " + str(urls)


def test_luhn_card_gate():
    """Only Luhn-valid 13-19 digit numbers count as card mentions.
    Controls: a valid Visa passes; a 16-digit number that fails Luhn does not;
    a 12-digit number is too short."""
    from thousand_eyes.modules.recovery_arm import _luhn

    assert _luhn("4111111111111111") is True, "classic test Visa must pass"
    assert _luhn("4111 1111 1111 1111") is True, "spaced form must pass (digits extracted)"
    assert _luhn("4111111111111112") is False, "a broken check digit must fail"
    assert _luhn("123456789012") is False, "12 digits is below the 13 floor"
    assert _luhn("41111111111111111111") is False, "20 digits is above the 19 ceiling"


def test_candidate_dedup_and_handle_extraction():
    """Sub-0.6 account hits render in the CANDIDATE section with the handle
    extracted from the title, deduped by (platform, handle) - the same account
    reported by two modules appears once."""
    from thousand_eyes.dossier import build
    from thousand_eyes.models import Finding

    def mk(source, title, conf=0.35, url="u"):
        return Finding(kind="account", source=source, title=title, url=url,
                       snippet="", tier=3, confidence=conf, evidence="handle_only", data={})

    fs = [mk("wmn", "GitHub : harshaxyz"),
          mk("maigret", "GitHub : harshaxyz"),          # same platform+handle -> dedup
          mk("sherlock", "Reddit : someuser")]         # different handle -> kept
    class R:
        pass
    r = R(); r.findings = fs; r.seed = "s@e.com"; r.seed_type = "email"
    out = build(r)
    cands = out.get("candidates") or []
    labels = [c[0] for c in cands]
    gh = [l for l in labels if l.startswith("GitHub")]
    assert len(gh) == 1, "duplicate platform+handle must collapse: " + str(labels)
    assert any("someuser" in l for l in labels), "a distinct handle must survive: " + str(labels)
    assert all("[candidate]" in l for l in labels), "every candidate line must be marked: " + str(labels)