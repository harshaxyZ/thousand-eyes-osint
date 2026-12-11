"""The investigation: nodes, claims, and the wildfire that spreads between them.

One email goes in. What comes out is a graph, not a list: an email node points at a handle
node, a handle node points at profiles, a profile points at the person's other handles, and
each of those points at more. Every edge is a claim with evidence attached, and a node only
becomes *confirmed* when its claim passes the gate. Confirmed nodes are what spawn new
work, so the graph is the search plan - there is no separate list of things to check.

Two rules hold everywhere in this module and they are the product:

  * Nothing is confirmed by assertion. A node is confirmed by evidence that passes the
    gate in core.evidence, and the evidence travels with the node from the moment it is
    created to the moment a line is printed.
  * A lead is not a fact. A node reached by a guess (the local part of an address, a name
    seen once) exists, but it is a lead: it can be searched, it cannot be printed.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field

from ..identity.ledger import ProofLedger
from .evidence import Evidence, independent, proved

# What a node can be. Keeping this closed is what stops a renderer from inventing a kind
# and printing something the gate never saw.
KINDS = ("email", "handle", "name", "phone", "domain", "profile", "breach", "ip")


@dataclass
class Node:
    kind: str
    value: str
    why: str = ""                    # how this node got here, in words
    parent: str = ""                 # label of the node that produced it
    confidence: float = 0.5
    depth: int = 0
    created_at: float = field(default_factory=time.time)
    expanded: bool = False           # the arms have been asked about it
    claims: list = field(default_factory=list)

    @property
    def label(self) -> str:
        return self.kind + ":" + self.value

    def add(self, field_name: str, value: str, ev: Evidence):
        for c in self.claims:
            if c.field == field_name and c.value.strip().lower() == str(value).strip().lower():
                c.add(ev)
                return c
        c = Claim(node=self.label, field=field_name, value=str(value).strip(), evidence=[ev])
        self.claims.append(c)
        return c

    def confirmed(self, field_name: str | None = None) -> bool:
        for c in self.claims:
            if field_name is not None and c.field != field_name:
                continue
            if c.proved():
                return True
        return False

    def best(self, field_name: str):
        """The strongest proved claim for a field, or None."""
        got = [c for c in self.claims if c.field == field_name and c.proved()]
        got.sort(key=lambda c: (-c.confidence(), -len(c.independent())))
        return got[0] if got else None

    def to_dict(self) -> dict:
        return {"kind": self.kind, "value": self.value, "why": self.why, "parent": self.parent,
                "confidence": round(self.confidence, 2), "depth": self.depth,
                "expanded": self.expanded,
                "claims": [c.to_dict() for c in self.claims if c.proved()]}


@dataclass
class Claim:
    node: str
    field: str
    value: str
    evidence: list = field(default_factory=list)

    def add(self, ev: Evidence) -> None:
        for e in self.evidence:
            if e.key() == ev.key():
                return
        self.evidence.append(ev)

    def independent(self) -> list:
        return independent(self.evidence)

    def proved(self) -> bool:
        return proved(self.evidence)

    def confidence(self) -> float:
        ind = self.independent()
        if any(e.email_keyed for e in ind):
            return 0.97
        return min(0.95, 0.55 + 0.2 * len(ind))

    def to_dict(self) -> dict:
        return {"field": self.field, "value": self.value,
                "confidence": round(self.confidence(), 2),
                "evidence": [e.to_dict() for e in self.independent()]}


@dataclass
class Investigation:
    """The whole run: one email, every node we reached, and what proves each one."""
    seed: str
    seed_kind: str = "email"
    nodes: dict = field(default_factory=dict)      # label -> Node
    edges: list = field(default_factory=list)      # (parent label, child label, why)
    # Every field claim the arms made, and the gate's decision about each one. The store
    # belongs to the investigation, so the dossier is printed from the investigation: there
    # is no second bookkeeping object to drift out of step with what the nodes say.
    claims: ProofLedger = field(default_factory=ProofLedger)
    started_at: float = field(default_factory=time.time)
    max_nodes: int = 400

    # -- writing -------------------------------------------------------------
    def add(self, kind: str, value: str, why: str = "", parent: str = "",
            confidence: float = 0.5) -> Node:
        if kind not in KINDS:
            raise ValueError("unknown node kind: " + str(kind))
        value = " ".join(str(value or "").split()).strip()
        if not value:
            raise ValueError("a node needs a value")
        label = kind + ":" + value.lower()
        node = self.nodes.get(label)
        if node is not None:
            # The same lead from two directions is one node with two reasons.
            if why and why not in node.why:
                node.why = (node.why + " · " + why).strip(" ·")
            node.confidence = max(node.confidence, confidence)
            return node
        if len(self.nodes) >= self.max_nodes:
            raise RuntimeError("node cap reached (" + str(self.max_nodes) + ")")
        node = Node(kind=kind, value=value, why=why, parent=parent, confidence=confidence,
                    depth=(self.nodes[parent].depth + 1) if parent in self.nodes else 0)
        self.nodes[label] = node
        if parent:
            self.edges.append((parent, label, why))
        return node

    def claim(self, kind: str, value: str, field_name: str, field_value: str,
              ev: Evidence, why: str = "", parent: str = "", confidence: float = 0.5):
        node = self.add(kind, value, why=why, parent=parent, confidence=confidence)
        return node.add(field_name, field_value, ev)

    # -- reading -------------------------------------------------------------
    def confirmed(self) -> list:
        return [n for n in self.nodes.values() if n.confirmed()]

    def leads(self) -> list:
        return [n for n in self.nodes.values() if not n.confirmed()]

    def frontier(self, kinds=None) -> list:
        """Nodes that can still be asked about: not expanded, and confirmed or plausible."""
        out = []
        for n in self.nodes.values():
            if n.expanded:
                continue
            if kinds and n.kind not in kinds:
                continue
            out.append(n)
        out.sort(key=lambda n: (-n.confidence, n.depth, n.label))
        return out

    def stats(self) -> dict:
        return {"nodes": len(self.nodes), "confirmed": len(self.confirmed()),
                "leads": len(self.leads()), "edges": len(self.edges),
                "elapsed": round(time.time() - self.started_at, 1)}

    def snapshot(self) -> dict:
        """What a renderer may print: proved nodes and their proved claims, nothing else."""
        return {"seed": self.seed, "stats": self.stats(),
                "nodes": [n.to_dict() for n in self.confirmed()]}
