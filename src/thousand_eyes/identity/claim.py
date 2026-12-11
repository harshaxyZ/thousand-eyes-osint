"""A claim is a value with its sources. A proof is one source saying it.

The rule the whole dossier hangs on: a claim is PRINTED only when at least two
independent sources agree. Independence is a property of the proof, not of the
claim: two quotes of the same API are one observation, so they are counted once.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urlsplit

# Evidence classes, strongest first. The class is a CEILING on confidence: a
# handle-reuse match stays weak however many sites repeat it, because they are
# all the same class of evidence (models.truth_score makes the same point).
CLASS_CEILING = {
    # A source keyed to the email itself is authoritative for that field: a gravatar
    # looked up by the address hash, a commit whose author email is that address, a
    # breach record naming the address, an account page whose owner is that address.
    # One of those is stronger than two handle matches, so it prints on its own -
    # and the line says which basis it has, so nobody has to trust a label.
    "email_keyed": 0.90,
    "body_named": 0.95,   # the body named this value in this person's own profile
    "pgp_uid": 0.90,      # a key UID
    "record": 0.88,       # a registry record
    "breach": 0.86,       # a breach row naming the seed
    "bio_link": 0.80,     # a link in a bio both ways
    "co_activity": 0.72,  # same time/place pattern
    "handle_only": 0.35,  # the same string appears; identity NOT established
    "profile_page": 0.60,  # a page at this handle names the handle: the account is real,
                           # whose it is, is not established by the page alone
}


def host_of(url: str) -> str:
    """The independence key for a proof: the site that said it.

    A proof with no URL is keyed by its source name instead (a local derivation,
    e.g. "email local-part -> handle").
    """
    u = (url or "").strip()
    if u.lower().startswith(("http://", "https://")):
        h = (urlsplit(u).hostname or "").lower()
        return h[4:] if h.startswith("www.") else h
    return ""


@dataclass(frozen=True)
class Proof:
    source: str
    url: str = ""
    snippet: str = ""
    evidence: str = "body_named"

    def key(self) -> str:
        return host_of(self.url) or ("src:" + self.source.strip().lower())

    def to_dict(self) -> dict:
        return {"source": self.source, "url": self.url, "snippet": self.snippet[:400],
                "evidence": self.evidence}


@dataclass
class Claim:
    field: str
    value: str
    proofs: list = field(default_factory=list)
    notes: str = ""

    # -- identity of the claim ------------------------------------------------
    def norm(self) -> tuple:
        return (self.field, " ".join(str(self.value).split()).strip().lower())

    def add(self, proof: Proof) -> None:
        if not proof.key():
            return
        for p in self.proofs:
            if p.key() == proof.key():
                # same site: one observation — keep the strongest evidence.
                # email_keyed > any other evidence class, regardless of snippet length.
                new_ceil = CLASS_CEILING.get(proof.evidence, 0.3)
                old_ceil = CLASS_CEILING.get(p.evidence, 0.3)
                if new_ceil > old_ceil or (new_ceil == old_ceil and len(proof.snippet) > len(p.snippet)):
                    self.proofs[self.proofs.index(p)] = proof
                return
        self.proofs.append(proof)

    # -- what may be printed -------------------------------------------------
    @property
    def independent(self) -> list:
        """One proof per site, strongest first."""
        best: dict = {}
        for p in self.proofs:
            k = p.key()
            if k not in best or CLASS_CEILING.get(p.evidence, 0.3) > CLASS_CEILING.get(
                    best[k].evidence, 0.3):
                best[k] = p
        return sorted(best.values(),
                      key=lambda p: -CLASS_CEILING.get(p.evidence, 0.3))

    @property
    def n_sources(self) -> int:
        return len(self.independent)

    @property
    def email_keyed(self) -> bool:
        return any(p.evidence in ("email_keyed", "breach") for p in self.independent)

    @property
    def confidence(self) -> float:
        """Two independent sources, or one source keyed to the email itself."""
        if not self.independent:
            return 0.0
        ceiling = max(CLASS_CEILING.get(p.evidence, 0.3) for p in self.independent)
        if self.n_sources < 2:
            if self.email_keyed:
                return round(min(ceiling, 0.75), 3)   # authoritative on its own
            return round(min(0.5, ceiling), 3)        # a lead, never a printed fact
        return round(min(ceiling, 0.6 + 0.2 * (self.n_sources - 2)), 3)

    @property
    def proved(self) -> bool:
        return self.n_sources >= 2 or self.email_keyed

    @property
    def basis(self) -> str:
        """How this claim stands up, in words the reader can check."""
        if self.n_sources >= 2:
            return "confirmed by %d independent sources" % self.n_sources
        if self.email_keyed:
            return "from a source tied to this email"
        if any(p.evidence in ("handle_only", "profile_page") for p in self.independent):
            # The account exists at a handle this run proved, and nothing on the page says
            # it is his. Said plainly, on the line, because on a real run the display names
            # of profiles sharing one handle disagreed with each other.
            return "at this handle; the page does not confirm it is theirs"
        return ""

    def urls(self) -> list:
        return [p.url for p in self.independent if p.url]

    def to_dict(self) -> dict:
        return {"field": self.field, "value": self.value, "proved": self.proved,
                "basis": self.basis,
                "confidence": self.confidence, "n_sources": self.n_sources,
                "proofs": [p.to_dict() for p in self.independent]}
