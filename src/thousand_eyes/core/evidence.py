"""Evidence: one observation, and the proof that it is true.

Everything the tool ever prints is built out of these. An Evidence is deliberately small
and deliberately boring: where it came from, what the source actually said, the url a
reader can open, and a hash of the bytes it was read from.

The hash is the part that is new, and it is what makes a dossier re-checkable. A line
printed today can be re-fetched tomorrow: if the hash still matches, the page still says
what we said it said; if it does not, the claim is marked stale instead of quietly aging
into a lie. Nothing else in the product can do that, and it costs one sha256 per fetch.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field


def _site(url: str) -> str:
    """The site a url belongs to, by registrable domain: docs.github.com -> github.com.

    Independence is counted per site, not per url. Two urls on the same site are one
    observation wearing two coats, which is the whole reason the gate asks for two
    independent sources rather than two links.
    """
    from urllib.parse import urlparse
    try:
        host = (urlparse(url or "").netloc or "").lower().replace("www.", "")
    except Exception:
        return ""
    parts = [p for p in host.split(".") if p]
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def digest(body: str | bytes) -> str:
    if isinstance(body, str):
        body = body.encode("utf-8", "replace")
    return hashlib.sha256(body or b"").hexdigest()


@dataclass
class Evidence:
    source: str                      # the arm that found it, e.g. "wmn", "github"
    url: str                         # the page a reader can open
    snippet: str = ""                # the exact text that proves it
    sha256: str = ""                 # hash of the body it was read from
    email_keyed: bool = False        # the source is keyed to the address itself
    fetched_at: float = field(default_factory=time.time)

    def site(self) -> str:
        return _site(self.url)

    def key(self) -> tuple:
        return (self.source, self.url, self.snippet[:120])

    def to_dict(self) -> dict:
        d = {"source": self.source, "url": self.url, "snippet": self.snippet,
             "fetched_at": round(self.fetched_at, 1)}
        if self.sha256:
            d["sha256"] = self.sha256
        if self.email_keyed:
            d["email_keyed"] = True
        return d


def independent(evs) -> list:
    """One evidence per site, strongest first (email-keyed beats anything else)."""
    best: dict = {}
    for e in evs or ():
        s = e.site() or e.source
        cur = best.get(s)
        if cur is None or (e.email_keyed and not cur.email_keyed):
            best[s] = e
    out = list(best.values())
    out.sort(key=lambda e: (not e.email_keyed, e.source))
    return out


def proved(evs) -> bool:
    """The gate, in one function: two independent sources, or one keyed to the email."""
    evs = independent(evs)
    if any(e.email_keyed for e in evs):
        return True
    return len(evs) >= 2
