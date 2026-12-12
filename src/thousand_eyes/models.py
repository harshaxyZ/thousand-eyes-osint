"""Thousand Eyes - evidence model.

Two hard rules, encoded in types:
  1. A finding exists because a response body said so: source + url + snippet.
  2. Nothing is deleted for being inconvenient - it is confirmed, or it carries
     the reason it could not be.
"""

from __future__ import annotations

import contextvars
import hashlib
import json
import time
from dataclasses import dataclass, field, asdict
from typing import Any

# The engine publishes each module's wall-clock grant here before invoking it;
# a self-deadline sweep takes min(its own budget, grant - margin) so a clamped
# module RETURNS its partial counts instead of being killed at the boundary.
_GRANT = contextvars.ContextVar("te_sweep_grant", default=0.0)


def publish_grant(deadline: float):
    """Engine-side: publish the moment this module must stop. Returns the token."""
    return _GRANT.set(deadline)


def sweep_deadline(seconds: float) -> float:
    """Sweep-side: the moment to self-stop. Outside an engine run (no grant)
    this is simply now + seconds; inside, the grant caps it with a 3s margin
    so the module finishes its decoy calibration and reports honestly."""
    now = time.time()
    g = _GRANT.get()
    if g - now > 3.0:
        return min(now + seconds, g - 3.0)
    return now + seconds

def request_timeout(deadline: float, cap: float = 10.0) -> float:
    """The timeout for one request inside a sweep: it may not outlive the sweep's own
    deadline. A flat 10s timeout is what let a sweep overrun its grant by up to 10s, and
    the engine then killed it with every candidate it had collected thrown away
    (measured: wmn found 10 profiles and the run kept 0)."""
    return max(0.4, min(cap, deadline - time.time()))


EVIDENCE_WEIGHT = {
    "body_named": 0.95,
    "pgp_uid": 0.90,
    "record": 0.88,
    "pHash": 0.85,
    "bio_link": 0.80,
    "co_activity": 0.72,
    "handle_only": 0.35,
}


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


@dataclass
class Finding:
    kind: str
    source: str
    title: str
    url: str = ""
    snippet: str = ""
    confidence: float = 1.0
    evidence: str = "body_named"
    seed: str = ""
    data: dict = field(default_factory=dict)
    tier: int = 2
    ts: float = field(default_factory=time.time)
    status: int | None = None
    emit_lead: dict | None = None

    def key(self) -> tuple:
        return (self.kind, (self.title or "").strip().lower(), (self.url or "").strip().lower())

    def digest(self) -> str:
        return sha256(self.source + "|" + self.url + "|" + self.snippet + "|" + self.title)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["sha256"] = self.digest()
        return d


@dataclass
class ModuleResult:
    findings: list = field(default_factory=list)
    error: str | None = None
    skipped: str | None = None
    checked: int = 1

    def ok(self) -> bool:
        return self.error is None and self.skipped is None


@dataclass
class Node:
    type: str
    value: str
    depth: int = 0
    parent: str = ""
    source: str = ""

    def key(self) -> tuple:
        return (self.type, self.value.strip().lower())


def truth_score(classes) -> float:
    """Noisy-OR over INDEPENDENT evidence classes. Repeated instances of the SAME
    class are ONE observation, not N proofs: 39 accounts sharing one handle is a
    single handle-reuse signal, not 39 independent confirmations. Without dedup the
    score falsely converges to 1.0 (seen live: wmn size=39 truth=1.0 evidence=handle_only,
    contradicting this file's own doctrine that handle reuse is 'a candidate (0.35),
    not a proof'). Dedupe first so a big cluster of one weak class stays weak."""
    miss = 1.0
    for c in set(classes):
        miss *= 1.0 - EVIDENCE_WEIGHT.get(c, 0.3)
    return round(1.0 - miss, 3)


def dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1, default=str)


# ---------------------------------------------------------------------------
# Account labels. A module titles an account in whatever shape its own API made
# convenient: "github.com/torvalds", "bluesky: torvalds.bsky.social",
# "npm packages by torvalds", "reddit user: torvalds". Splitting the title on
# ':' produced the literal word "profile" as a handle on a live run
# ("github : profile"), which reads as a fact and is not one. The handle is
# derived from the profile URL first (the one field every module sets), then
# from the title, and junk words are never accepted as a handle.
# ---------------------------------------------------------------------------

_NOT_A_HANDLE = {
    "", "profile", "profiles", "user", "users", "u", "me", "account", "accounts",
    "home", "index", "search", "people", "person", "member", "members", "id",
    "about", "settings", "login", "signup", "www", "html", "public",
}


def _handle_candidate(value: str) -> str:
    v = str(value or "").strip().strip("/").lstrip("@").strip()
    if not v or " " in v or v.lower() in _NOT_A_HANDLE:
        return ""
    if v.isdigit():
        return ""
    if v.lower().endswith((".html", ".htm", ".php", ".json")):
        return ""
    return v


def handle_of(f) -> str:
    """The handle an account finding actually points at ('' when there is none)."""
    d = f.data or {}
    for key in ("handle", "username", "login", "acct"):
        h = _handle_candidate(d.get(key))
        if h:
            return h

    # The title is the module's own claim about the identifier ("Platform: handle",
    # "packages by handle", "user: handle"), so it wins over the URL - but only when
    # it yields a real handle. "github: profile" yields the junk word and falls through.
    title = str(f.title or "").strip()
    for sep in (":", " by ", " user: "):
        if sep in title:
            h = _handle_candidate(title.split(sep)[-1])
            if h:
                return h

    u = str(f.url or "")
    if u.lower().startswith(("http://", "https://")):
        from urllib.parse import urlsplit, parse_qs
        p = urlsplit(u)
        q = parse_qs(p.query or "")
        for key in ("actor", "username", "user", "handle", "id", "text", "q"):
            for raw in q.get(key, []):
                # "maintainer:torvalds" / "user:torvalds" -> torvalds
                h = _handle_candidate(str(raw).split(":")[-1])
                if h:
                    return h
        for seg in reversed([s for s in p.path.split("/") if s]):
            h = _handle_candidate(seg)
            if h:
                return h
    return ""


def platform_of(f) -> str:
    """The platform label for an account line - a name, never a URL fragment."""
    p = str((f.data or {}).get("platform") or "").strip()
    if p:
        return p
    title = str(f.title or "").strip()
    if ":" in title:
        head = title.split(":", 1)[0].strip()
        if head and not head.lower().startswith(("http://", "https://")):
            return head
    u = str(f.url or "")
    if u.lower().startswith(("http://", "https://")):
        from urllib.parse import urlsplit
        host = urlsplit(u).netloc.lower()
        host = host[4:] if host.startswith("www.") else host
        parts = [x for x in host.split(".") if x]
        if len(parts) >= 2:
            return parts[-2]
        if parts:
            return parts[0]
    return title.split(" ")[0] if title else str(f.source or "?")
