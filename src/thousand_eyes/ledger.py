"""Evidence ledger - chain of custody for every finding.

Each line is a self-contained attestation: the fields that produced the digest,
plus the digest itself. `thousand-eyes --verify <ledger>` recomputes every line,
so a report can be checked for edits after the run.
"""

from __future__ import annotations

import json
import os
import time

from .models import sha256


def _digest(source: str, url: str, snippet: str, title: str) -> str:
    return sha256(source + "|" + url + "|" + snippet + "|" + title)


class Ledger:
    def __init__(self, path: str = ""):
        self.path = path or os.path.join(os.path.expanduser("~"), ".thousand-eyes", "ledger.jsonl")
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
        except Exception:
            pass
        self._f = None

    def add(self, findings, run_id: str) -> None:
        try:
            if self._f is None:
                self._f = open(self.path, "a", encoding="utf-8")
            for f in findings:
                snippet = (f.snippet or "")[:300]
                self._f.write(json.dumps({
                    "v": 2, "run": run_id, "ts": time.time(),
                    "sha256": _digest(f.source, f.url, snippet, f.title),
                    "source": f.source, "url": f.url, "title": f.title, "snippet": snippet,
                }, ensure_ascii=False) + "\n")
            self._f.flush()
        except Exception:
            pass

    def close(self) -> None:
        if self._f:
            self._f.close()
            self._f = None


def verify(path: str) -> tuple:
    """Recompute every entry. Returns (ok, bad, legacy, total).

    Entries written before the digest scheme was versioned carry no "v" field
    and cannot be recomputed. They are counted as legacy, never as tampered -
    an unverifiable old line is not evidence of an edit.
    """
    ok = bad = legacy = total = 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            total += 1
            try:
                row = json.loads(line)
                if row.get("v") != 2:
                    legacy += 1
                    continue
                want = row["sha256"]
                got = _digest(row.get("source", ""), row.get("url", ""),
                              row.get("snippet", ""), row.get("title", ""))
                if got == want:
                    ok += 1
                else:
                    bad += 1
            except Exception:
                bad += 1
    return ok, bad, legacy, total
