"""One clock for the whole run, with room set aside for the parts that must happen.

A run has a wall clock. Inside it, some work is optional and some is not: the sweep can be
cut short, the verification of what the sweep found cannot, and the page reading that turns
an account into a person needs its own seconds or it never happens. The old pipeline got
this wrong in a way that cost real findings - the sweep and its verification spent the
reserve, and the page reading read two fields out of twelve accounts.

So the budget is explicit. A worker asks whether it may spend, and a reserve is a promise
that those seconds are not available to anyone else.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class Budget:
    seconds: float
    started_at: float = field(default_factory=time.time)
    reserves: dict = field(default_factory=dict)     # name -> seconds held back

    def spent(self) -> float:
        return time.time() - self.started_at

    def remaining(self) -> float:
        return self.seconds - self.spent()

    def reserve(self, name: str, seconds: float) -> None:
        self.reserves[name] = max(0.0, float(seconds))

    def reserved_for(self, name: str) -> float:
        return float(self.reserves.get(name, 0.0))

    def available(self, name: str = "") -> float:
        """What `name` may spend now: what is left, minus everyone else's reserve."""
        held = sum(v for k, v in self.reserves.items() if k != name)
        return max(0.0, self.remaining() - held)

    def expired(self, floor: float = 0.0) -> bool:
        return self.remaining() <= floor

    def eta(self, done: int, total: int) -> float:
        """Seconds left, estimated from the work already done. 0 when nothing is left."""
        if done <= 0 or total <= 0:
            return max(0.0, self.remaining())
        per = self.spent() / done
        return max(0.0, per * (total - done))

    def to_dict(self) -> dict:
        return {"seconds": self.seconds, "spent": round(self.spent(), 1),
                "remaining": round(self.remaining(), 1),
                "reserves": {k: round(v, 1) for k, v in self.reserves.items()}}
