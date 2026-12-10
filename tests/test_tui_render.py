"""The renderer's contract, locked into the suite.

Every assertion here is one of the rules the tool exists for: sections appear in
order, a section with nothing proved appears nowhere at all, every finding
carries its proof urls, and a terminal that cannot draw colour gets plain text
with no escape codes in it. If one of these breaks, the interface is lying to
someone about a person, which is the only bug this tool cannot ship.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest

from thousand_eyes.dossier_model import Dossier, Line, Section
from thousand_eyes.tui import render, theme


def L(text, *proofs):
    return Line(text=text, proofs=list(proofs))


def dossier(sections, seed="subject@example.org", **kw):
    return Dossier(seed_email=seed, sections=sections, **kw)


def plain(d, width=100):
    return render.to_plain(render.build(d, width=width, plain=True))


# -- order -------------------------------------------------------------------

def test_sections_render_in_the_dossiers_order():
    d = dossier([
        Section(1, "Who they are", [L("Full name: Asha Rao", "https://a.example/1", "https://b.example/1")]),
        Section(5, "Age and date of birth", [L("Date of birth: 2004-03-11", "https://a.example/2")]),
        Section(9, "Accounts", [L("GitHub: asha", "https://github.com/asha", "https://b.example/3")]),
    ])
    doc = render.build(d, width=100, plain=True)
    labels = [ln.label for ln in doc.kinds("section")]
    titles = [ln.text for ln in doc.kinds("section")]
    assert labels == ["01", "05", "09"]
    assert titles == ["Who they are", "Age and date of birth", "Accounts"]
    # and the same order survives serialisation
    text = render.to_plain(doc)
    assert text.index("Who they are") < text.index("Age and date of birth") < text.index("Accounts")


def test_numbering_comes_from_the_dossier_not_the_position():
    # the dossier numbers its sections; a gap in the numbers is not a gap to fill
    d = dossier([Section(3, "Phone", [L("Phone: +91 ...", "https://a.example/1")]),
                 Section(12, "Leaks and exposed logins", [L("Breach: one", "https://a.example/2")])])
    doc = render.build(d, width=100, plain=True)
    assert [ln.label for ln in doc.kinds("section")] == ["03", "12"]


# -- absence -----------------------------------------------------------------

def test_a_section_absent_from_the_dossier_renders_nothing():
    d = dossier([Section(1, "Who they are", [L("Full name: Asha Rao", "https://a.example/1")]),
                 Section(5, "Age and date of birth", [L("Age: 22", "https://a.example/2")])])
    text = plain(d)
    for absent in ("Social", "Accounts", "Leaks", "Where they are", "Gender", "Professional"):
        assert absent not in text


def test_a_section_with_no_lines_renders_no_heading():
    # a hand-made dossier can carry an empty section; the renderer still shows nothing
    d = dossier([Section(1, "Who they are", [L("Full name: Asha Rao", "https://a.example/1")]),
                 Section(7, "Social", [])])
    doc = render.build(d, width=100, plain=True)
    assert [ln.label for ln in doc.kinds("section")] == ["01"]
    assert "Social" not in render.to_plain(doc)


@pytest.mark.parametrize("word", ["not found", "no results", "n/a", "N/A", "none found", "unknown"])
def test_no_placeholder_wording_ever_appears(word):
    d = dossier([Section(1, "Who they are", [L("Full name: Asha Rao", "https://a.example/1")])])
    assert word.lower() not in plain(d).lower()


def test_counts_describe_the_page_not_the_object():
    # an empty section must not be counted in the header either
    d = dossier([Section(1, "Who they are", [L("Full name: A", "https://a.example/1")]),
                 Section(7, "Social", [])])
    text = plain(d)
    assert "1 section" in text
    assert "2 sections" not in text


def test_an_entirely_empty_dossier_still_says_something_true():
    d = dossier([])
    text = plain(d)
    assert "THOUSAND EYES" in text
    assert "nothing here met the proof bar" in text
    # and it does not pretend to have sections or findings
    assert "0 sections" not in text and "0 findings" not in text


# -- proofs ------------------------------------------------------------------

def test_every_lines_proof_urls_appear_in_order():
    d = dossier([Section(7, "Social", [
        L("Instagram: @asha", "https://www.instagram.com/asha/", "https://github.com/asha"),
        L("Reddit: u/asha", "https://www.reddit.com/user/asha"),
    ])])
    doc = render.build(d, width=100, plain=True)
    proofs = render.item_proofs(doc)
    assert proofs == ["https://www.instagram.com/asha/", "https://github.com/asha",
                      "https://www.reddit.com/user/asha"]
    text = render.to_plain(doc)
    for url in proofs:
        assert url in text


def test_a_line_with_no_proof_still_renders_its_text():
    d = dossier([Section(2, "The email", [L("Email: subject@example.org")])])
    text = plain(d)
    assert "Email: subject@example.org" in text


def test_label_and_value_are_printed_exactly_as_given():
    d = dossier([Section(1, "Who they are", [L("Full name: Asha Rao", "https://a.example/1")])])
    doc = render.build(d, width=100, plain=True)
    item = doc.kinds("item")[0]
    assert item.label == "Full name"
    assert item.value == "Asha Rao"


def test_control_bytes_in_a_finding_cannot_repaint_the_terminal():
    d = dossier([Section(1, "Who they are",
                         [L("Full name: A\x1b[2JB\x1b]0;pwned\x07", "https://a.example/\x1b[31m1")])])
    text = plain(d)
    assert "\x1b" not in text
    assert "\x07" not in text


# -- degradation -------------------------------------------------------------

def test_narrow_terminal_is_plain_and_has_no_escape_codes():
    d = dossier([Section(1, "Who they are", [L("Full name: Asha Rao", "https://a.example/1")])])
    caps = theme.Caps(width=50, height=24, color=True, interactive=True, tty=True)
    assert caps.plain is True
    text = render.to_plain(render.build(d, width=caps.width, plain=True))
    assert "\x1b" not in text
    assert max(len(line) for line in text.splitlines()) <= 50


def test_no_color_produces_no_escape_codes(monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")

    class TTY:
        def isatty(self):
            return True

    caps = theme.detect(stream=TTY(), columns=120)
    assert caps.color is False
    assert caps.plain is True


def test_dumb_terminal_is_plain(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "dumb")

    class TTY:
        def isatty(self):
            return True

    assert theme.detect(stream=TTY(), columns=120).plain is True


def test_piped_stdout_is_plain(monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.setenv("TERM", "xterm-256color")

    class NotTTY:
        def isatty(self):
            return False

    caps = theme.detect(stream=NotTTY(), columns=200)
    assert caps.plain is True


def test_a_wide_colour_terminal_keeps_the_colour_render():
    caps = theme.Caps(width=120, height=40, color=True, interactive=True, tty=True)
    assert caps.plain is False
    d = dossier([Section(1, "Who they are", [L("Full name: Asha Rao", "https://a.example/1")])])
    rich = render.to_rich(render.build(d, width=120, plain=False))
    assert rich is not None


def test_long_values_wrap_under_the_finding_not_at_column_zero():
    d = dossier([Section(1, "Who they are", [
        L("What they are: student at a university with a name long enough to need wrapping",
          "https://a.example/1")])])
    text = plain(d, width=60)
    for line in text.splitlines():
        assert len(line) <= 60
    # the continuation is indented, not flush left
    body = [ln for ln in text.splitlines() if "student at a university" in ln][0]
    assert body.startswith("   ")


def test_a_narrow_header_keeps_the_totals_out_of_the_way():
    d = dossier([Section(1, "Who they are", [L("Full name: A", "https://a.example/1")])])
    narrow = render.build(d, width=80, plain=False)
    header = " ".join(ln.text for ln in narrow.kinds("meta"))
    assert "proof links" not in header      # shortened at 80 columns
    wide = render.build(d, width=120, plain=False)
    assert "proof link" in " ".join(ln.text for ln in wide.kinds("meta"))
    # and the total is still in the document, at the bottom
    assert "1 proof link" in " ".join(ln.text for ln in narrow.kinds("meta") + narrow.kinds("note"))


def test_rules_never_fill_the_last_column():
    d = dossier([Section(1, "Who they are", [L("Full name: A", "https://a.example/1")])])
    for width in (80, 60, 120):
        doc = render.build(d, width=width, plain=True)
        text = render.to_plain(doc)
        for line in text.splitlines():
            if set(line.strip()) == {"-"}:
                assert len(line) <= width - 1, (width, len(line))
            if set(line.strip()) == {"="}:
                assert len(line) <= width - 1, (width, len(line))


def test_a_thousands_of_lines_dossier_renders_quickly_and_completely():
    import time
    lines = [L("Account %04d: handle%04d" % (i, i), "https://example.com/u/%04d" % i,
               "https://other.example/%04d" % i) for i in range(3000)]
    d = dossier([Section(9, "Accounts", lines)])
    t0 = time.time()
    text = render.to_plain(render.build(d, width=100, plain=True))
    took = time.time() - t0
    assert took < 3.0
    assert "3000 findings" in text
    assert "https://example.com/u/2999" in text      # the last line is there
