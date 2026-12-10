"""The renderer's contract, locked into the suite.

Every assertion here is one of the rules the tool exists for: sections appear in
order, a section with nothing proved appears nowhere at all, every finding
carries its proof urls, and a terminal that cannot draw colour gets plain text
with no escape codes in it. If one of these breaks, the interface is lying to
someone about a person, which is the only bug this tool cannot ship.
"""

import sys
import json
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

import pytest

from thousand_eyes.dossier_model import Dossier, Line, Section
from thousand_eyes.tui import pager, render, report, theme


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


def test_the_header_is_a_cover_and_the_page_counts_its_links_once():
    d = dossier([Section(1, "Who they are", [L("Full name: A", "https://a.example/1")])])
    for width in (80, 120):
        doc = render.build(d, width=width, plain=False)
        header = " ".join(ln.text for ln in doc.kinds("meta"))
        assert "1 section" in header and "1 finding" in header
        assert "proof" not in header
        # counted once, in the closing block, not again in the footer
        assert "proof link" not in " ".join(ln.text for ln in doc.kinds("note"))
        assert "can be opened and checked" in " ".join(ln.text for ln in doc.kinds("closing"))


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


def test_a_long_section_says_how_long_it_is():
    lines = [L("Account %d: h%d" % (i, i), "https://p.example/u/%d" % i) for i in range(9)]
    d = dossier([Section(9, "Accounts", lines)])
    doc = render.build(d, width=80, plain=True)
    assert doc.kinds("section")[0].value == "9"
    assert "Accounts  (9)" in render.to_plain(doc)
    # a short section does not get one: a count of one is noise
    small = dossier([Section(1, "Who they are", [L("Full name: A", "https://a.example/1")])])
    assert render.build(small, width=80, plain=True).kinds("section")[0].value == ""


def test_a_proof_repeated_under_many_findings_is_flagged_once_not_suppressed():
    shared = "https://github.com/harshaxyZ"
    lines = [L("Account %d: h%d" % (i, i), shared, "https://p.example/u/%d" % i)
             for i in range(8)]
    d = dossier([Section(9, "Accounts", lines)])
    doc = render.build(d, width=100, plain=True)
    # every line still carries it
    assert render.item_proofs(doc).count(shared) == 8
    notes = " ".join(ln.text for ln in doc.kinds("note"))
    assert "shared proof under 8 findings: " + shared in notes
    # and it is said once, not once per finding
    assert notes.count(shared) == 1


def test_a_proof_under_a_few_findings_is_not_flagged():
    shared = "https://github.com/harshaxyZ"
    lines = [L("Account %d: h%d" % (i, i), shared) for i in range(3)]
    d = dossier([Section(9, "Accounts", lines)])
    doc = render.build(d, width=100, plain=True)
    assert "shared proof" not in " ".join(ln.text for ln in doc.kinds("note"))


def test_urls_are_printed_byte_identical():
    url = "https://github.com/search?q=subject12345%40gmail.com&type=commits"
    d = dossier([Section(1, "Who they are", [L("Full name: Harsha N", url)])])
    assert url in render.to_plain(render.build(d, width=100, plain=True))


# -- lines with no public link ----------------------------------------------

def test_a_line_with_no_public_link_is_marked_and_explained_once():
    note = "from a source tied to this email (no public link: local check)"
    lines = [L("Account: Atlassian (registered with this email)") for _ in range(6)]
    for ln in lines:
        ln.note = note
    lines.append(L("GitHub: harshaxyZ", "https://github.com/harshaxyZ"))
    d = dossier([Section(9, "Accounts", lines)])
    doc = render.build(d, width=100, plain=True)
    text = render.to_plain(doc)

    markers = [ln.marker for ln in doc.kinds("item")]
    assert markers.count("*") == 6 and markers[-1] == ""
    # the explanation appears once, not six times
    assert text.count(note) == 1
    # and every unlinked line is still there, in full
    assert text.count("Account: Atlassian") == 6


def test_a_mixed_section_says_how_many_are_checkable():
    lines = [L("Account: A"), L("Account: B"), L("GitHub: g", "https://github.com/g")]
    for ln in lines[:2]:
        ln.note = "local check"
    doc = render.build(dossier([Section(9, "Accounts", lines)]), width=100, plain=True)
    subs = [ln.text for ln in doc.kinds("sub")]
    assert subs == ["1 of 3 with a public link"]


def test_a_section_where_every_line_has_a_link_gets_no_subtitle():
    lines = [L("Instagram: a", "https://instagram.com/a"), L("Reddit: b", "https://reddit.com/u/b")]
    doc = render.build(dossier([Section(7, "Social", lines)]), width=100, plain=True)
    assert doc.kinds("sub") == []


def test_the_colour_render_marks_a_line_that_has_no_link():
    lines = [L("Account: A"), L("GitHub: g", "https://github.com/g")]
    lines[0].note = "local check"
    doc = render.build(dossier([Section(9, "Accounts", lines)]), width=100, plain=False)
    assert doc.kinds("item")[0].marker == "\u2020"      # a dagger in colour
    plain_doc = render.build(dossier([Section(9, "Accounts", lines)]), width=100, plain=True)
    assert plain_doc.kinds("item")[0].marker == "*"      # ascii when plain


def test_a_long_url_wraps_at_a_boundary_and_is_never_altered():
    url = "https://github.com/search?q=author-email%3Asubject12345@gmail.com&type=commits"
    d = dossier([Section(1, "Who they are", [L("Full name: Harsha N", url)])])
    doc = render.build(d, width=80, plain=True)
    chunks = [ln.text for ln in doc.kinds("proof")]
    assert len(chunks) > 1
    assert "".join(chunks) == url          # nothing added, nothing lost
    # the break lands on a boundary, not inside a parameter
    assert chunks[0][-1] in "&?#/=" or chunks[1][0] in "&?#/="
    text = render.to_plain(doc)
    for line in text.splitlines():
        assert len(line) <= 80


# -- what the page adds up to -----------------------------------------------

def test_the_closing_block_counts_the_page_and_nothing_else():
    lines = [L("Account: A"), L("Account: B"), L("Account: C"),
             L("GitHub: g", "https://github.com/g"), L("Reddit: r", "https://reddit.com/u/r")]
    for ln in lines[:3]:
        ln.note = "local check"
    d = dossier([Section(9, "Accounts", lines)], leads_held=35)
    doc = render.build(d, width=100, plain=True)
    closing = [ln.text for ln in doc.kinds("closing")]
    assert closing == [
        "5 findings, all from the one address on the cover.",
        "2 carry a public link; 3 do not.",
        "35 more leads were held back, unproved.",
    ]
    # and every number in it is a number on the page
    assert len(doc.kinds("item")) == 5
    assert sum(1 for ln in doc.kinds("item") if ln.proofs) == 2


def test_the_closing_block_says_nothing_when_everything_is_checkable():
    d = dossier([Section(7, "Social", [L("Instagram: a", "https://instagram.com/a"),
                                      L("Reddit: b", "https://reddit.com/u/b")])])
    closing = [ln.text for ln in render.build(d, width=100, plain=True).kinds("closing")]
    assert closing == ["2 findings, all from the one address on the cover.",
                       "Every one of them can be opened and checked."]


def test_the_closing_block_stays_short_on_a_nearly_empty_dossier():
    d = dossier([Section(1, "Who they are", [L("Full name: A", "https://a.example/1")])])
    doc = render.build(d, width=100, plain=True)
    closing = [ln.text for ln in doc.kinds("closing")]
    assert closing == ["1 finding, all from the one address on the cover.",
                       "It can be opened and checked."]
    # the block is shorter than the dossier it closes
    assert len(doc.kinds("closing")) <= 4


def test_no_closing_block_when_there_is_nothing_to_close():
    doc = render.build(dossier([]), width=100, plain=True)
    assert doc.kinds("closing") == [] and doc.kinds("closing_title") == []


def test_the_closing_block_never_advises():
    d = dossier([Section(9, "Accounts", [L("Account: A")])])
    text = " ".join(ln.text for ln in render.build(d, width=100, plain=True).kinds("closing"))
    for word in ("should", "must", "recommend", "risk", "advise", "consider", "careful"):
        assert word not in text.lower()


def test_a_single_finding_is_never_called_them():
    d = dossier([Section(1, "Who they are", [L("Full name: A", "https://a.example/1")])])
    text = " ".join(ln.text for ln in render.build(d, width=100, plain=True).kinds("closing"))
    assert "them" not in text and "they" not in text
    assert "It can be opened and checked." in text


# -- paging a report taller than the window ---------------------------------

def test_a_short_dossier_is_never_paged():
    caps = theme.Caps(width=100, height=30, color=True, interactive=True, tty=True)
    assert pager.needed(29, caps) is False
    assert pager.needed(31, caps) is True


def test_no_pager_without_a_person_at_the_terminal():
    tall = 400
    for caps in (theme.Caps(width=100, height=30, color=False, interactive=True, tty=True),
                 theme.Caps(width=100, height=30, color=True, interactive=True, tty=False),
                 theme.Caps(width=100, height=30, color=True, interactive=False, tty=True)):
        assert pager.needed(tall, caps) is False


def test_paging_covers_every_line_and_drops_none():
    for total in (1, 29, 30, 31, 33, 96):
        per = 29
        n = pager.pages(total, per)
        seen = 0
        for page in range(n):
            seen += len(range(total)[page * per:(page + 1) * per])
        assert seen == total


def test_the_pager_foot_says_where_you_are():
    assert pager.FOOT.format(page=1, pages=2).startswith("page 1 of 2")
    assert "q: quit" in pager.END


# -- a report too long to read on screen -------------------------------------

def test_three_screens_is_still_a_report_and_four_is_a_file():
    caps = theme.Caps(width=100, height=30, color=True, interactive=True, tty=True)
    per = pager.rows(caps)                     # 29
    assert pager.long(per * 3, caps) is False  # three screens: page it
    assert pager.long(per * 3 + 1, caps) is True


def test_the_file_is_named_after_the_address_and_keeps_an_earlier_run(tmp_path):
    txt, js, earlier = report.paths("subject12345@gmail.com", str(tmp_path))
    assert os.path.basename(txt) == "subject12345-at-gmail.com.txt"
    assert os.path.basename(js) == "subject12345-at-gmail.com.json"
    assert earlier == ""

    open(txt, "w").write("an earlier run\n")
    txt2, js2, earlier2 = report.paths("subject12345@gmail.com", str(tmp_path))
    assert os.path.basename(txt2) == "subject12345-at-gmail.com-2.txt"
    assert os.path.basename(js2) == "subject12345-at-gmail.com-2.json"
    assert earlier2 == txt
    # and the earlier run is untouched
    assert open(txt).read() == "an earlier run\n"


def test_the_written_report_keeps_every_finding_and_ends_with_the_closing(tmp_path):
    d = dossier([Section(9, "Accounts",
                         [L("Account: A%d" % i, "https://a.example/%d" % i) for i in range(40)])])
    doc = render.build(d, width=100, plain=True)
    written = report.write(d, doc, str(tmp_path))
    assert written["error"] == ""
    text = open(written["txt"]).read()
    for i in range(40):
        assert "Account: A%d" % i in text      # nothing dropped from the file
    assert "what this adds up to" in text
    last = text.rstrip().splitlines()[-2:]
    assert last[0].strip() == "40 findings, all from the one address on the cover."
    assert last[1].strip() == "Every one of them can be opened and checked."


def test_the_written_json_reads_back_into_the_same_dossier(tmp_path):
    from thousand_eyes.tui.loader import dossier_from_dict

    d = dossier([Section(9, "Accounts", [L("Account: A", "https://a.example/1")])],
                leads_held=35)
    doc = render.build(d, width=100, plain=True)
    written = report.write(d, doc, str(tmp_path))
    back = dossier_from_dict(json.load(open(written["json"])))
    assert back.seed_email == d.seed_email
    assert [s.title for s in back.sections] == [s.title for s in d.sections]
    assert back.leads_held == 35


def test_the_file_line_says_how_many_are_missing_and_where_they_are():
    d = dossier([Section(9, "Accounts", [L("Account: A")])])
    doc = render.build(d, width=80, plain=True)
    note = render.add_file_note(render.sub(doc, []), 1192, "harsha-at-gmail.com.txt", "harsha-at-gmail.com.json")
    text = render.to_plain(note)
    assert "the other 1192 findings are in harsha-at-gmail.com.txt (and .json)" in text
    assert "an earlier run" not in text


# -- a section that brings its own summary -----------------------------------

def test_a_section_note_is_printed_once_and_replaces_the_derived_line():
    d = dossier([Section(9, "Accounts",
                         [L("Canva"), L("Figma"), L("GitHub: h", "https://github.com/h")])])
    d.sections[0].note = "3 accounts . 1 with a public profile link . 2 from a registration check"
    doc = render.build(d, width=100, plain=True)
    subs = [ln.text for ln in doc.kinds("sub")]
    assert subs == ["3 accounts . 1 with a public profile link . 2 from a registration check"]
    # the derived line would only repeat half of it
    assert not any("with a public link" in s for s in subs)


def test_a_long_section_note_wraps_instead_of_running_off_the_page():
    d = dossier([Section(9, "Accounts", [L("Canva")])])
    d.sections[0].note = ("15 accounts . 1 with a public profile link . 14 from a "
                          "registration check keyed on this address")
    text = render.to_plain(render.build(d, width=60, plain=True))
    assert max(len(ln) for ln in text.splitlines()) <= 60


def test_a_dossier_without_a_section_note_still_gets_the_derived_line():
    d = dossier([Section(9, "Accounts", [L("Canva"), L("GitHub: h", "https://github.com/h")])])
    assert "1 of 2 with a public link" in " ".join(
        ln.text for ln in render.build(d, width=100, plain=True).kinds("sub"))


# -- coverage ---------------------------------------------------------------

def test_the_closing_block_says_how_many_checks_ran_and_how_many_gaps():
    d = dossier([Section(1, "Who they are", [L("Full name: A", "https://a.example/1")])])
    d.meta = {"arms_run": 30, "gaps": ["a: 403", "b: timeout"]}
    closing = [ln.text for ln in render.build(d, width=100, plain=True).kinds("closing")]
    assert closing[-1] == "30 checks were run; 2 did not return a result."


def test_no_coverage_line_when_the_dossier_did_not_ship_the_counts():
    d = dossier([Section(1, "Who they are", [L("Full name: A", "https://a.example/1")])])
    d.meta = {}
    text = " ".join(ln.text for ln in render.build(d, width=100, plain=True).kinds("closing"))
    assert "checks were run" not in text
    d.meta = {"arms_run": 30}
    text = " ".join(ln.text for ln in render.build(d, width=100, plain=True).kinds("closing"))
    assert "30 checks were run; every one returned a result." in text


def test_the_coverage_line_never_advises():
    d = dossier([Section(1, "Who they are", [L("Full name: A", "https://a.example/1")])])
    d.meta = {"arms_run": 30, "gaps": ["a: 403"]}
    text = " ".join(ln.text for ln in render.build(d, width=100, plain=True).kinds("closing"))
    for word in ("should", "must", "recommend", "risk", "advise", "consider", "careful", "safe"):
        assert word not in text.lower()
