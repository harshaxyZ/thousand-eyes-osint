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


def _plural(n: int, one: str, many: str) -> str:
    return str(n) + " " + (one if n == 1 else many)


def _counts(doc: Doc) -> list:
    """Counts of what is actually on the page.

    Read off the rendered document rather than off the dossier's own totals, so
    the header can never claim more than the reader can see.
    """
    sections = len(doc.kinds("section"))
    items = len(doc.kinds("item"))
    proofs = len(doc.kinds("proof"))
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

    for number, title, lines in dossier.flat():
        # A section with nothing proved is absent from the dossier; if one is
        # handed to us anyway it renders nothing - no heading, no placeholder.
        if not lines:
            continue
        doc.add("blank")
        doc.add("section", _safe(title), label="%02d" % int(number))
        doc.add("rule", "thin")
        for line in lines:
            text = _safe(getattr(line, "text", "") or "")
            proofs = tuple(_safe(p) for p in (getattr(line, "proofs", ()) or ()))
            label, value = split_label(text)
            _add_item(doc, label, value, text, proofs, avail, width)

    # Counts of the page itself, not of the dossier object, so the header can
    # never claim more than the reader can see.
    tail = _counts(doc)
    foot_extra = tail[2:] if width < 92 else []
    note = list(foot_extra)
    if getattr(dossier, "leads_held", 0):
        # A count, never the values: these are the claims that did not clear the
        # proof bar, and showing them would be showing unproved facts.
        note.append(str(dossier.leads_held) + " leads held back")
    if (getattr(dossier, "meta", None) or {}).get("sample"):
        note.append("sample data")
    if note:
        doc.add("blank")
        doc.add("note", sep.join(note))
    conflicts = getattr(dossier, "conflicts", None) or []
    if conflicts:
        doc.add("blank")
        doc.add("conflict", _plural(len(conflicts), "conflicting source",
                                    "conflicting sources"))

    # Header, written last because it counts what was built.
    head = []
    head.append(DocLine("blank"))
    head.append(DocLine("title", "THOUSAND EYES" + (" / DOSSIER" if plain else "  \u00b7  DOSSIER")))
    seed = _safe(getattr(dossier, "seed_email", ""))
    meta = [seed] if seed else []
    # A narrow window gets the short header: what the page is, not every total.
    # Whatever the header drops moves to the footer, so nothing is lost.
    short = width < 92
    meta.extend(tail[:2] if short else tail)
    for line in _pack(meta, sep, avail):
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


def _add_item(doc: Doc, label: str, value: str, text: str, proofs: tuple,
              avail: int, width: int) -> None:
    """One finding, then its proofs. Long values wrap under themselves."""
    first = len(label) + 2 if label else 0
    room = max(16, avail - first)
    body = value if label else text
    chunks = textwrap.wrap(body, width=room, break_long_words=True,
                           break_on_hyphens=False) or [""]
    doc.add("item", text, label=label, value=chunks[0], proofs=())
    rest_width = max(16, avail)
    for chunk in chunks[1:]:
        for sub in textwrap.wrap(chunk, width=rest_width, break_long_words=True,
                                 break_on_hyphens=False):
            doc.add("cont", sub)
    for p in proofs:
        # A url is one token: never break it mid-path, let it sit on its own line.
        doc.add("proof", p)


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
            out.append(head)
            out.append("-" * max(8, min(len(head), w - 1)))
        elif ln.kind == "rule":
            if ln.text == "thin":
                continue
            out.append("=" * max(8, min(72, w - 1)))
        elif ln.kind == "item":
            body = (ln.label + ": " + ln.value) if ln.label else ln.text
            out.append(INDENT + body)
        elif ln.kind == "cont":
            out.append(" " * (len(INDENT) + 2) + ln.text)
        elif ln.kind == "proof":
            out.append(PROOF_INDENT + ln.text)
        elif ln.kind in ("note", "conflict"):
            out.append(INDENT + ln.text)
    return "\n".join(out).rstrip() + "\n"


# ---------------------------------------------------------------------------
# The colour render. Same Doc, styled.
# ---------------------------------------------------------------------------

def to_rich(doc: Doc):
    from rich.console import Group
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
            out.append(t)
        elif ln.kind == "cont":
            out.append(Text(" " * (len(INDENT) + 2) + ln.text, style=BODY))
        elif ln.kind == "proof":
            # openable where the terminal supports it; plain text where it does not
            out.append(Text(PROOF_INDENT + ln.text,
                            style=QUIET + " link " + ln.text))
        elif ln.kind == "note":
            out.append(Text(INDENT + ln.text, style=QUIET))
        elif ln.kind == "conflict":
            out.append(Text(INDENT + ln.text, style=ALERT))
    return Group(*out)


def item_proofs(doc: Doc) -> list:
    """Every proof url in the document, in order. Used by tests and by `--links`."""
    return [ln.text for ln in doc.lines if ln.kind == "proof"]
