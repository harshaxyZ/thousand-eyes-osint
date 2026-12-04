"""The candidate rule, locked into the suite.

The dossier's honesty contract: a sub-0.6 account hit is a CANDIDATE (may be a
different person sharing the handle) and must never render as a confirmed
account - on the terminal path OR in the shared HTML artifact. These tests
build a stub result with both tiers and assert the split holds everywhere.
"""

import io
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from thousand_eyes.models import Finding
from thousand_eyes import report


def _stub_result():
    r = type("R", (), {})()
    r.findings = [
        # confirmed tier: >= 0.6
        Finding(kind="account", source="maigret", title="GitHub: seeduser",
                url="https://github.com/seeduser", snippet="profile", tier=2,
                confidence=0.9, evidence="rule_match", data={}),
        # candidate tier: < 0.6 - must NOT fold into ACCOUNTS
        Finding(kind="account", source="maigret", title="Telegram: seeduser",
                url="https://t.me/seeduser", snippet="profile", tier=3,
                confidence=0.35, evidence="handle_only", data={}),
        # history row (signal kind) - dossier.build gates scrub-map rows on a
        # non-empty url, so this must carry one to render as HISTORY
        Finding(kind="signal", source="scrub-map", title="VANISHED since last run: X",
                url="https://scrub.example/removed/x", snippet="absent now", tier=3,
                confidence=1.0, evidence="snapshot_diff", data={"change": "removed"}),
    ]
    r.seed = "seed@example.com"
    r.seed_type = "email"
    r.failures = [("gdelt", "timed out - a gap, not a negative")]
    r.skipped = [("searx", "needs TE_SEARX_URL")]
    r.stats = {"modules": 10, "ok": 9, "failed": 1, "skipped": 0,
               "findings": 3, "requests": 5, "cached": 0, "elapsed": 1,
               "sites_checked": 0, "sites_found": 0, "leads": 0, "max_leads": 0,
               "ghost": 0}
    r.ghost = {"decoy": "d@d.invalid", "findings": 0, "modules": 0}
    return r


class _Console:
    def __init__(self):
        self.lines = []

    def print(self, *a, **k):
        self.lines.append(" ".join(str(x) for x in a))

    def rule(self, *a, **k):
        pass


def test_html_artifact_splits_candidates_out_of_accounts():
    r = _stub_result()
    path = report.write_html(r, "/tmp/_test_dossier.html")
    body = open(path, encoding="utf-8").read()
    # confirmed tier renders under ACCOUNTS
    assert "<h2>ACCOUNTS (1)</h2>" in body, "confirmed account missing"
    # candidate tier renders under its own labeled heading, not folded in
    assert "CANDIDATE ACCOUNTS (unconfirmed - may be a different person) (1)" in body, \
        "candidate heading missing"
    assert "<h2>ACCOUNTS (2)</h2>" not in body, "candidates folded into ACCOUNTS"
    # history rows relabeled, never generic SIGNALS
    assert "<h2>HISTORY (1)</h2>" in body, "HISTORY label missing"
    assert "<h2>SIGNALS (1)</h2>" not in body, "signal rows still labeled SIGNALS"


def test_terminal_dossier_keeps_candidates_separate():
    r = _stub_result()
    con = _Console()
    report.print_dossier(r, con)
    text = "\n".join(con.lines)
    assert "CANDIDATE ACCOUNTS" in text, "candidate section missing on terminal path"
    assert "HISTORY" in text, "history section missing on terminal path"
    # the confirmed account line must NOT appear under the candidates label
    cand_block = text.split("CANDIDATE ACCOUNTS")[1].split("HISTORY")[0]
    assert "seeduser" not in cand_block or "Telegram" in cand_block, \
        "a confirmed-tier account leaked into the candidate block"