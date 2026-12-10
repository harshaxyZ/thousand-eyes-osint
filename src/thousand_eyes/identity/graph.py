"""The lead graph: a confirmed fact spawns the next questions.

v1 walked one hop and stopped. The brief asks for spread: the email confirms a
name, the name confirms an employer, the employer confirms a domain, the domain
confirms infrastructure, and each hop is only taken when the previous one is
proved. Bounded on three axes so a laptop survives it: depth, node count, and
per-hop fan-out.
"""

from __future__ import annotations

from dataclasses import dataclass, field

CONFIRMED = 0.6   # a lead at or above this may spawn children


@dataclass
class Lead:
    kind: str
    value: str
    depth: int = 0
    parent: str = ""
    why: str = ""
    confidence: float = 0.0
    children: list = field(default_factory=list)

    def key(self) -> tuple:
        return (self.kind, " ".join(str(self.value).split()).strip().lower())

    def label(self) -> str:
        return self.kind + ":" + self.value


class LeadGraph:
    def __init__(self, max_nodes: int = 400, max_depth: int = 4, fanout: int = 12):
        self.max_nodes = max(4, int(max_nodes))
        self.max_depth = max(1, int(max_depth))
        self.fanout = max(1, int(fanout))
        self._nodes: dict = {}
        self._expanded: set = set()
        self.capped = 0

    # -- writing -------------------------------------------------------------
    def add(self, lead: Lead) -> Lead | None:
        """Add a lead. Returns the node (new or existing), or None if refused."""
        if not str(lead.value or "").strip():
            return None
        if lead.depth > self.max_depth:
            self.capped += 1
            return None
        k = lead.key()
        if k in self._nodes:
            node = self._nodes[k]
            node.confidence = max(node.confidence, lead.confidence)
            return node
        if len(self._nodes) >= self.max_nodes:
            self.capped += 1
            return None
        node = lead
        node.value = " ".join(str(lead.value).split()).strip()
        self._nodes[k] = node
        return node

    def expand(self, lead: Lead, children) -> list:
        """Record that a lead was expanded, and take its children (bounded)."""
        if lead is None:
            return []
        self._expanded.add(lead.key())
        if lead.confidence < CONFIRMED:
            return []
        if lead.depth >= self.max_depth:
            return []
        added = []
        for child in list(children)[: self.fanout]:
            child.depth = lead.depth + 1
            child.parent = lead.label()
            node = self.add(child)
            if node is not None:
                added.append(node)
                lead.children.append(node.label())
        return added

    # -- reading -------------------------------------------------------------
    def get(self, kind: str, value: str) -> Lead | None:
        return self._nodes.get((kind, " ".join(str(value).split()).strip().lower()))

    def nodes(self) -> list:
        return sorted(self._nodes.values(), key=lambda n: (n.depth, -n.confidence))

    def confirmed(self) -> list:
        return [n for n in self.nodes() if n.confidence >= CONFIRMED]

    def frontier(self) -> list:
        """Confirmed leads that have not been expanded yet - the next wave."""
        return [n for n in self.confirmed() if n.key() not in self._expanded]

    def depth_reached(self) -> int:
        return max([n.depth for n in self._nodes.values()], default=0)

    def stats(self) -> dict:
        return {"nodes": len(self._nodes), "expanded": len(self._expanded),
                "confirmed": len(self.confirmed()), "frontier": len(self.frontier()),
                "max_depth": self.depth_reached(), "capped": self.capped}
