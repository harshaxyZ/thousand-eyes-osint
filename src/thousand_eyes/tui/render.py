"""Render a Dossier. Pure functions: no I/O, no clock, no network, no engine.

This module reads `Dossier.sections` and nothing else - not the ledger, not the
graph, not a module's own output. A renderer that can look at raw evidence is a
renderer that can invent a fact, and this tool cannot afford that bug. Every
string printed here comes from `Section.title`, `Line.text` or `Line.proofs`;
the only text added is structure (numbering, rules) and the counts the dossier
itself reports.

Two serialisers share one document model so they cannot drift apart: the colour
view and the plain view are the same facts, drawn twice. Wrapping happens here,
once, so a narrow terminal never gets a ragged continuation hanging at column 0.
"""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass, field

from .theme import ACCENT, ALERT, BODY, QUIET

# A finding's text can carry a third-party display name, and a display name can
# carry terminal control bytes. The CLI strips them for the same reason; the
# interface must too, or a profile name can repaint the terminal.
_TERM_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f\x80-\x9f]")

INDENT = "   "          # one finding sits inside the section
PROOF_INDENT = "     "  # its proofs sit inside the finding


@dataclass(frozen=True)
class DocLine:
    """One line of the document, before any styling exists."""

    kind: str                  # title | meta | section | rule | item | cont | proof | note | conflict | blank
    text: str = ""
    label: str = ""            # item: the "Full name" half of "Full name: Harsha N"
    value: str = ""            # item: the value half
    proofs: tuple = ()         # item: proof urls, strongest first
    marker: str = ""           # item: footnote marker for a line with no public link
    pad: int = 0               # spaces before the marker, so markers line up


@dataclass
class Doc:
    width: int = 80
    plain: bool = True
    lines: list = field(default_factory=list)

    def add(self, kind: str, text: str = "", **kw) -> None:
        self.lines.append(DocLine(kind=kind, text=text, **kw))

    def kinds(self, kind: str) -> list:
        return [ln for ln in self.lines if ln.kind == kind]


def split_label(text: str) -> tuple:
    """'Full name: Harsha N' -> ('Full name', 'Harsha N').

    The dossier writes every line as label + value; splitting it is presentation,
    not interpretation - both halves are printed exactly as given. A line with no
    label is returned whole as the value.
    """
    head, sep, tail = text.partition(": ")
    if sep and 0 < len(head) <= 40:
        return head, tail
    return "", text


def _wrap(text: str, width: int, indent: str = "", break_long: bool = True) -> list:
    return textwrap.wrap(text, width=max(12, width - len(indent)), initial_indent=indent,
                         subsequent_indent=indent, break_long_words=break_long,
                         break_on_hyphens=False) or [indent.rstrip()]


def _safe(text) -> str:
    return _TERM_CTRL.sub("", text) if isinstance(text, str) else str(text or "")


# A url is one token and must stay byte-identical, so it is never altered to fit.
# When it does not fit, it continues on the next line at a natural boundary, so the
# break never looks like part of the address.
# Preferred break characters, most meaningful first: keep a query parameter whole
# rather than slicing it at its '='.
URL_BREAKS = "&?#/="


def _url_chunks(url: str, avail: int) -> list:
    """Split a url into lines that fit, at boundaries, changing nothing."""
    out, rest = [], url
    while len(rest) > avail:
        window = rest[:avail]
        cut = -1
        for ch in URL_BREAKS:
            pos = window.rfind(ch)
            if pos > 0:
                cut = pos
                break
        if cut <= 0:
            cut = avail - 1
        out.append(rest[:cut + 1])
        rest = rest[cut + 1:]
    if rest:
        out.append(rest)
    return out or [url]


def _pack(bits, sep: str, avail: int) -> list:
    """Join short pieces into lines that fit, never breaking inside a piece."""
    lines, cur = [], ""
    for bit in bits:
        if not bit:
            continue
        if not cur:
            cur = bit
        elif len(cur) + len(sep) + len(bit) <= avail:
            cur += sep + bit
        else:
            lines.append(cur)
            cur = bit
    if cur:
        lines.append(cur)
    return lines


def _wrap_text(text: str, avail: int) -> list:
    """Wrap prose at spaces. The closing block is sentences, not fixed columns."""
    words, lines, cur = text.split(), [], ""
    for word in words:
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= avail:
            cur += " " + word
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [text]


# A url under more lines than this stops reading as proof and starts reading as
# decoration; the renderer still prints every one of them, and says so once.
SHARED_PROOF_THRESHOLD = 5


def _shared_proofs(doc: Doc) -> list:
    counts = {}
    for ln in doc.kinds("item"):
        for url in ln.proofs:
            counts[url] = counts.get(url, 0) + 1
    return sorted(((u, n) for u, n in counts.items() if n > SHARED_PROOF_THRESHOLD),
                  key=lambda p: (-p[1], p[0]))


def _mark(n: int, plain: bool) -> str:
    """One marker for every line that has no public link.

    A digit reads as a count of something when it sits sixty columns from its
    line; a dagger reads as a reference and cannot be mistaken for a number. In
    plain text it is an asterisk, because a dumb terminal may not have a dagger.
    """
    return "*" if plain else "\u2020"


def _plural(n: int, one: str, many: str) -> str:
    return str(n) + " " + (one if n == 1 else many)


def _counts(doc: Doc) -> list:
    """Counts of what is actually on the page.

    Read off the rendered document rather than off the dossier's own totals, so
    the header can never claim more than the reader can see.
    """
    sections = len(doc.kinds("section"))
    items = len(doc.kinds("item"))
    # Count urls, not the lines they were wrapped onto: a long proof that needed
    # two lines is still one proof.
    proofs = sum(len(ln.proofs) for ln in doc.kinds("item"))
    bits = []
    if sections:
        bits.append(_plural(sections, "section", "sections"))
    if items:
        bits.append(_plural(items, "finding", "findings"))
    if proofs:
        bits.append(_plural(proofs, "proof link", "proof links"))
    return bits


def build(dossier, width: int = 80, plain: bool = True) -> Doc:
    """The whole dossier as an ordered document, in the dossier's own order."""
    doc = Doc(width=width, plain=plain)
    sep = "  |  " if plain else "  \u00b7  "
    avail = max(20, width - len(INDENT))
    notes = {}          # note text -> marker number, in the order it is first needed
    seed = _safe(getattr(dossier, "seed_email", ""))
    section_notes = {}
    for sec in (getattr(dossier, "sections", None) or []):
        text = _safe(getattr(sec, "note", "") or "").strip()
        if text:
            section_notes[int(getattr(sec, "number", 0) or 0)] = text

    for number, title, lines in dossier.flat():
        # A section with nothing proved is absent from the dossier; if one is
        # handed to us anyway it renders nothing - no heading, no placeholder.
        if not lines:
            continue
        doc.add("blank")
        # A section long enough to scroll past its own heading gets a count, read
        # off the section itself, so the reader knows how far the list runs.
        count = str(len(lines)) if len(lines) >= 6 else ""
        doc.add("section", _safe(title), label="%02d" % int(number), value=count)
        doc.add("rule", "thin")
        # A section that mixes externally checkable findings with email-keyed ones
        # says so once, here, instead of repeating it under fifteen lines. When
        # the section brings its own summary, that wins: it is written from the
        # data and says more than a count of links can.
        own = section_notes.get(int(number))
        if own:
            for part in _wrap_text(own, avail):
                doc.add("sub", part)
        else:
            linked = sum(1 for ln in lines if (getattr(ln, "proofs", ()) or ()))
            if 0 < linked < len(lines):
                doc.add("sub", str(linked) + " of " + str(len(lines)) + " with a public link")
        for line in lines:
            text = _safe(getattr(line, "text", "") or "")
            proofs = tuple(_safe(p) for p in (getattr(line, "proofs", ()) or ()))
            label, value = split_label(text)
            marker = ""
            if not proofs:
                # No public page to point at. Say why once, at the bottom, and mark
                # the line so the reader can tell which lines are which at a glance.
                note_text = _safe(getattr(line, "note", "") or "").strip() or "no public link recorded"
                if note_text not in notes:
                    notes[note_text] = len(notes) + 1
                marker = _mark(notes[note_text], plain)
            _add_item(doc, label, value, text, proofs, avail, width, marker)
            # What the account's own page stated, printed under the line it belongs to,
            # each with the url it was read from.
            for got in (getattr(line, "fields", ()) or ()):
                try:
                    f_label, f_value, f_url = got[0], got[1], got[2]
                except Exception:
                    continue
                doc.add("cont", PROOF_INDENT + _safe(str(f_label)) + ": " + _safe(str(f_value)))
                if f_url:
                    doc.add("proof", PROOF_INDENT + _safe(str(f_url)))

    # Counts of the page itself, not of the dossier object, so the header can
    # never claim more than the reader can see.
    tail = _counts(doc)
    head_counts = [c for c in tail if "proof" not in c]
    # The proof total is not repeated down here. The closing block already says
    # how many findings carry a public link, and two counts of the same page
    # side by side read as a repeat, not as information.
    foot_extra = []
    if notes:
        doc.add("blank")
        for text, n in sorted(notes.items(), key=lambda kv: kv[1]):
            doc.add("note_ref", _mark(n, plain) + " " + text)
        doc.add("blank")
    note = list(foot_extra)
    shared = _shared_proofs(doc)
    for url, n in shared:
        # Never suppress it - a shared url is still the evidence that was recorded.
        # Say it once so it reads as a pattern instead of as decoration repeated
        # under every line.
        note.append("shared proof under " + _plural(n, "finding", "findings") + ": " + url)
    if (getattr(dossier, "meta", None) or {}).get("sample"):
        note.append("sample data")
    if note:
        doc.add("blank")
        doc.add("note", sep.join(note))
    _add_closing(doc, dossier, seed, sep)

    conflicts = getattr(dossier, "conflicts", None) or []
    if conflicts:
        doc.add("blank")
        doc.add("conflict", _plural(len(conflicts), "unresolved conflict",
                                    "unresolved conflicts"))


    # Header, written last because it counts what was built.
    head = []
    head.append(DocLine("blank"))
    head.append(DocLine("title", "THOUSAND EYES" + (" / DOSSIER" if plain else "  \u00b7  DOSSIER")))
    # The top of the page is a cover, not a summary row: what this is, whose it is,
    # and how much of it there is. The proof total belongs with the other
    # honest-limits facts at the bottom.
    if seed:
        head.append(DocLine("meta", seed))
    for line in _pack(head_counts, sep, avail):
        head.append(DocLine("meta", line))
    head.append(DocLine("rule"))
    doc.lines[:0] = head

    if not doc.kinds("section"):
        # An entirely empty dossier is a real outcome, and a blank screen reads as
        # a crash. Say the one true thing instead, in the same quiet voice.
        doc.add("blank")
        doc.add("note", "nothing here met the proof bar")
    doc.add("blank")
    return doc


def _add_closing(doc: Doc, dossier, seed: str, sep: str) -> None:
    """What the page adds up to, counted off the page.

    Every number here is a count of something already printed above it: findings,
    how many of those have a public link, and how many leads the dossier says it
    held back. No advice, no risk score, no claim the page does not support. It
    says nothing at all when the page has nothing on it.
    """
    items = doc.kinds("item")
    if not items:
        return
    n = len(items)
    linked = sum(1 for ln in items if ln.proofs)
    unlinked = n - linked

    doc.add("blank")
    doc.add("closing_title", "what this adds up to")
    head = "1 finding" if n == 1 else str(n) + " findings"
    if seed:
        # "on the cover" keeps this a statement about the page: the address is
        # printed at the top, every finding is printed under it.
        head += ", all from the one address on the cover"
    doc.add("closing", head + ".")

    one = n == 1
    if linked and unlinked:
        # Scoped to the page: the section above counts its own lines, this counts
        # every finding in the dossier, so the sentence says which it is counting.
        doc.add("closing", str(linked) + " carry a public link; "
                              + str(unlinked) + " do not.")
    elif linked:
        doc.add("closing", "It can be opened and checked." if one
                else "Every one of them can be opened and checked.")
    else:
        doc.add("closing", "It has no public link of its own." if one
                else "None of them has a public link of its own.")

    held = int(getattr(dossier, "leads_held", 0) or 0)
    if held:
        doc.add("closing", str(held) + " more leads were held back, unproved.")

    # Coverage, not reassurance: how many checks ran and how many came back with
    # nothing. A dossier with no leak section cannot otherwise be told apart from
    # one that never looked, and this line is the difference. Only counts the
    # dossier actually shipped: no arms_run, no line.
    meta = getattr(dossier, "meta", None) or {}
    ran = meta.get("arms_run")
    gaps = meta.get("gaps")
    if isinstance(ran, int) and ran > 0:
        if isinstance(gaps, list) and gaps:
            doc.add("closing", str(ran) + " checks were run; " + str(len(gaps))
                                  + " did not return a result.")
        else:
            doc.add("closing", str(ran) + " checks were run; every one returned a result.")


def _add_item(doc: Doc, label: str, value: str, text: str, proofs: tuple,
              avail: int, width: int, marker: str = "") -> None:
    """One finding, then its proofs. Long values wrap under themselves."""
    first = len(label) + 2 if label else 0
    room = max(16, avail - first)
    body = value if label else text
    chunks = textwrap.wrap(body, width=room, break_long_words=True,
                           break_on_hyphens=False) or [""]
    # Right-align the marker so the marks form one column instead of trailing each
    # line at whatever x its text happened to end. When there is no room, it
    # follows the text instead of overwriting it.
    body = ((label + ": ") if label else "") + chunks[0]
    room = width - 1 - len(marker) - len(INDENT) - len(body)
    pad = max(0, room) if marker else 0
    # proofs ride on the item for counting; the serialisers draw them from the
    # separate "proof" lines so a long url can wrap without altering it
    doc.add("item", text, label=label, value=chunks[0], proofs=proofs, marker=marker, pad=pad)
    rest_width = max(16, avail)
    for chunk in chunks[1:]:
        for sub in textwrap.wrap(chunk, width=rest_width, break_long_words=True,
                                 break_on_hyphens=False):
            doc.add("cont", sub)
    for p in proofs:
        for chunk in _url_chunks(p, max(12, avail)):
            doc.add("proof", chunk)


def to_plain(doc: Doc) -> str:
    """The plain render: ASCII, wrapped, no escape codes, no box drawing."""
    out = []
    w = doc.width
    for ln in doc.lines:
        if ln.kind == "blank":
            out.append("")
        elif ln.kind == "title":
            out.append(ln.text)
        elif ln.kind == "meta":
            out.append(INDENT + ln.text)
        elif ln.kind == "section":
            head = (ln.label + "  " + ln.text) if ln.label else ln.text
            if ln.value:
                head += "  (" + ln.value + ")"
            out.append(head)
            out.append("-" * max(8, min(len(head), w - 1)))
        elif ln.kind == "rule":
            if ln.text == "thin":
                continue
            out.append("=" * max(8, min(72, w - 1)))
        elif ln.kind == "item":
            body = (ln.label + ": " + ln.value) if ln.label else ln.text
            if ln.marker:
                body += " " * max(2, ln.pad) + ln.marker
            out.append(INDENT + body)
        elif ln.kind == "sub":
            for part in _wrap_text(ln.text, max(16, w - len(INDENT))):
                out.append(INDENT + part)
        elif ln.kind == "cont":
            out.append(" " * (len(INDENT) + 2) + ln.text)
        elif ln.kind == "proof":
            out.append(PROOF_INDENT + ln.text)
        elif ln.kind == "closing_title":
            out.append("")
            out.append(INDENT + ln.text)
            out.append("-" * max(8, min(len(ln.text), w - 1)))
        elif ln.kind == "closing":
            for part in _wrap_text(ln.text, max(16, w - len(INDENT))):
                out.append(INDENT + part)
        elif ln.kind in ("note", "conflict", "note_ref"):
            out.append(INDENT + ln.text)
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------------------
# The colour render. Same Doc, styled.
# ---------------------------------------------------------------------------

def to_rich(doc: Doc):
    from rich.console import Group

    return Group(*to_rich_lines(doc))


def to_rich_lines(doc: Doc) -> list:
    """The same document as one renderable per line, so a pager can cut it up."""
    from rich.rule import Rule
    from rich.text import Text

    out = []
    for ln in doc.lines:
        if ln.kind == "blank":
            out.append(Text(""))
        elif ln.kind == "title":
            t = Text(INDENT)
            word, _, rest = ln.text.partition("  ·  ")
            t.append(word, style="bold " + ACCENT)
            if rest:
                t.append("  ·  " + rest, style="bold " + ACCENT)
            out.append(t)
        elif ln.kind == "meta":
            out.append(Text(INDENT + ln.text, style=QUIET))
        elif ln.kind == "section":
            t = Text(INDENT)
            if ln.label:
                t.append(ln.label + "  ", style="bold " + ACCENT)
            t.append(ln.text, style="bold " + BODY)
            if ln.value:
                t.append("   " + ln.value, style=QUIET)
            out.append(t)
        elif ln.kind == "rule":
            out.append(Rule(style=QUIET, characters="─"))
        elif ln.kind == "item":
            t = Text(INDENT)
            if ln.label:
                t.append(ln.label + ": ", style=QUIET)
                t.append(ln.value, style=BODY)
            else:
                t.append(ln.text, style=BODY)
            if ln.marker:
                t.append(" " * max(2, ln.pad))
                t.append(ln.marker, style=QUIET)
            out.append(t)
        elif ln.kind == "sub":
            for part in _wrap_text(ln.text, max(16, doc.width - len(INDENT))):
                out.append(Text(INDENT + part, style=QUIET))
        elif ln.kind == "cont":
            out.append(Text(" " * (len(INDENT) + 2) + ln.text, style=BODY))
        elif ln.kind == "proof":
            # openable where the terminal supports it; plain text where it does not
            out.append(Text(PROOF_INDENT + ln.text,
                            style=QUIET + " link " + ln.text))
        elif ln.kind == "closing_title":
            out.append(Text(""))
            out.append(Text(INDENT + ln.text, style="bold " + ACCENT))
            out.append(Text("\u2500" * max(8, doc.width - 1), style=QUIET))
        elif ln.kind == "closing":
            for part in _wrap_text(ln.text, max(16, doc.width - len(INDENT))):
                out.append(Text(INDENT + part, style=BODY))
        elif ln.kind in ("note", "note_ref"):
            out.append(Text(INDENT + ln.text, style=QUIET))
        elif ln.kind == "conflict":
            out.append(Text(INDENT + ln.text, style=ALERT))
    return out


def sub(doc: Doc, lines: list) -> Doc:
    """The same page settings around a slice of the document."""
    return Doc(width=doc.width, plain=doc.plain, lines=list(lines))


def add_file_note(doc: Doc, more: int, txt: str, js: str = "", earlier: str = "") -> Doc:
    """Where the rest of a long report is, in the closing block's own voice.

    Only ever says what was actually written: the count of findings that are not
    on this screen, the file the app made, and an earlier run if one was there.
    """
    avail = max(16, doc.width - len(INDENT))
    doc.add("blank")
    line = ("the other " + str(more) + (" finding is in " if more == 1 else " findings are in ")
            + txt)
    if js:
        line += " (and .json)"
    for part in _wrap_text(line, avail):
        doc.add("closing", part)
    if earlier:
        for part in _wrap_text("an earlier run of this address is in " + earlier, avail):
            doc.add("closing", part)
    return doc


def item_proofs(doc: Doc) -> list:
    """Every proof url in the document, in order. Used by tests and by `--links`."""
    return [ln.text for ln in doc.lines if ln.kind == "proof"]
