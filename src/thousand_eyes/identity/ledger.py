"""The ledger: every claim anyone made, and the decision about what is proved.

Two jobs, both about honesty:
  * merge claims about the same field+value so independent sources accumulate;
  * refuse to pick a winner when the sources disagree. A conflict with equal
    support prints nothing, because printing the louder guess is how a dossier
    starts lying.
"""

from __future__ import annotations

from .claim import Claim, Proof
from .fields import MULTI_FIELDS


class ProofLedger:
    def __init__(self, min_sources: int = 2):
        self.min_sources = max(2, int(min_sources))
        self._by_field: dict[str, list[Claim]] = {}

    # -- writing -------------------------------------------------------------
    def add(self, field: str, value, proof: Proof, notes: str = "") -> Claim | None:
        v = " ".join(str(value or "").split()).strip()
        if not v:
            return None
        bucket = self._by_field.setdefault(field, [])
        for c in bucket:
            if c.norm() == (field, v.lower()):
                c.add(proof)
                if notes and notes not in c.notes:
                    c.notes = (c.notes + " " + notes).strip()
                return c
        c = Claim(field=field, value=v, proofs=[proof] if proof.key() else [], notes=notes)
        bucket.append(c)
        return c

    def add_many(self, field: str, value, proofs, notes: str = "") -> Claim | None:
        c = None
        for p in proofs:
            c = self.add(field, value, p, notes)
        return c

    # -- reading -------------------------------------------------------------
    def claims(self, field: str) -> list:
        """Every claim for a field, strongest first (proved beats lead, then confidence)."""
        rows = list(self._by_field.get(field, []))
        return sorted(rows, key=lambda c: (not c.proved, -c.confidence, c.value.lower()))

    def fields(self) -> list:
        return [f for f in self._by_field if self._by_field[f]]

    def conflict(self, field: str) -> list:
        """Two or more DIFFERENT values both proved -> the field is undecidable.

        Returns the tied values (empty when there is a clean winner or no proof).
        """
        proved = [c for c in self._by_field.get(field, []) if c.proved]
        if len(proved) < 2:
            return []
        best = max(c.n_sources for c in proved)
        top = [c for c in proved if c.n_sources == best]
        return top if len(top) > 1 else []

    def winner(self, field: str) -> Claim | None:
        """The one proved claim for a field, or None (unproved, or tied conflict)."""
        if self.conflict(field):
            return None
        proved = [c for c in self._by_field.get(field, []) if c.proved]
        if not proved:
            return None
        return max(proved, key=lambda c: (c.n_sources, c.confidence))

    def proved(self) -> dict:
        """field -> winning Claim. Only what may be printed."""
        out = {}
        for f in self.fields():
            w = self.winner(f)
            if w is not None:
                out[f] = w
        return out

    def leads(self) -> list:
        """Claims with exactly one source: never printed, but they feed the graph."""
        out = []
        for f in self.fields():
            for c in self._by_field[f]:
                if not c.proved:
                    out.append(c)
        return sorted(out, key=lambda c: -c.confidence)

    def stats(self) -> dict:
        proved = self.proved()
        return {
            "claims": sum(len(v) for v in self._by_field.values()),
            "fields": len(self.fields()),
            "proved": len(proved),
            "leads": len(self.leads()),
            # a many-valued field (accounts, breaches) is not a conflict; excluding them
            # here keeps the ledger's count and the dossier's count the same number
            "conflicts": sorted(f for f in self.fields()
                                if f not in MULTI_FIELDS and self.conflict(f)),
        }
