"""The dossier as data: 12 sections, proved lines only, each line with its proof.

This is the contract between the engine and the interface. The TUI renders
`Dossier.sections` (a list of Section, in order) and nothing else; it never reads the ledger, so a presentation bug
cannot invent a fact and a proof bug cannot be papered over by the renderer.

A line is (text, proof_urls). A section with no proved line is omitted entirely -
the brief is explicit that "not found" is never printed, and an empty heading
still tells the reader something false: that we looked and it was not there.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .identity.fields import LABEL_OF, MULTI_FIELDS, SECTION_OF, SECTIONS, prints


@dataclass
class Line:
    text: str
    proofs: list = field(default_factory=list)   # urls, strongest first
    note: str = ""

    def to_dict(self) -> dict:
        return {"text": self.text, "proofs": list(self.proofs), "note": self.note}


@dataclass
class Section:
    number: int
    title: str
    lines: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"number": self.number, "title": self.title,
                "lines": [ln.to_dict() for ln in self.lines]}


@dataclass
class Dossier:
    seed_email: str = ""
    sections: list = field(default_factory=list)
    meta: dict = field(default_factory=dict)
    leads_held: int = 0        # unproved claims kept back (count only, never the values)
    conflicts: list = field(default_factory=list)

    @classmethod
    def from_ledger(cls, ledger, seed_email: str = "", meta: dict | None = None) -> "Dossier":
        by_section: dict = {}
        for fld in LABEL_OF:
            if fld in MULTI_FIELDS:
                # a person has many accounts; every proved one is its own line
                rows = [c for c in ledger.claims(fld) if prints(fld, c)]
                rows.sort(key=lambda c: (-c.confidence, c.value.lower()))
            else:
                w = ledger.winner(fld)
                rows = [w] if prints(fld, w) else []
            for claim in rows:
                by_section.setdefault(SECTION_OF[fld], []).append(
                    Line(text=LABEL_OF[fld] + ": " + claim.value,
                         proofs=claim.urls(),
                         note=claim.basis + ("" if claim.urls()
                                             else " (no public link: local check)")))
        secs = []
        for num, title in SECTIONS:
            lines = by_section.get(num) or []
            if lines:
                secs.append(Section(number=num, title=title, lines=lines))
        st = ledger.stats()
        return cls(seed_email=seed_email, sections=secs,
                   meta=dict(meta or {}),
                   leads_held=st.get("leads", 0),
                   conflicts=[c for c in st.get("conflicts", [])
                              if c not in MULTI_FIELDS])

    def flat(self) -> list:
        """(number, title, lines) in order - what a renderer iterates."""
        return [(s.number, s.title, s.lines) for s in self.sections]

    def is_empty(self) -> bool:
        return not any(s.lines for s in self.sections)

    def counts(self) -> dict:
        return {"sections": len(self.sections),
                "lines": sum(len(s.lines) for s in self.sections),
                "proof_links": sum(len(ln.proofs) for s in self.sections for ln in s.lines),
                "leads_held": self.leads_held,
                "conflicts": len(self.conflicts)}

    def to_dict(self) -> dict:
        return {"seed_email": self.seed_email, "meta": self.meta,
                "counts": self.counts(),
                "sections": [s.to_dict() for s in self.sections]}


def render_text(d: "Dossier") -> str:
    """Plain text for a terminal that is not the interactive interface.

    Proof urls go on their own indented line: every line carries its proof, and the
    reader can check it without the tool asking to be trusted.
    """
    out = []
    out.append("THOUSAND EYES · dossier for " + (d.seed_email or "?"))
    c = d.counts()
    out.append("%d sections · %d proved lines · %d proof links · %d leads held back (unproved)"
               % (c["sections"], c["lines"], c["proof_links"], c["leads_held"]))
    for s in d.sections:
        out.append("")
        out.append("%d. %s" % (s.number, s.title.upper()))
        for ln in s.lines:
            out.append("   " + ln.text)
            if ln.note:
                out.append("     basis: " + ln.note)
            for u in ln.proofs:
                out.append("     proof: " + u)
    if d.is_empty():
        out.append("")
        out.append("Nothing is proved by two independent sources yet, so nothing is printed.")
    gaps = (d.meta or {}).get("gaps") or []
    if gaps:
        out.append("")
        out.append("gaps (a source that refused, never a negative): %d" % len(gaps))
        for g in gaps:
            out.append("   " + g)
    return "\n".join(out)
