"""Evidence ledger - chain of custody for every finding."""

from __future__ import annotations

import json
import os
import time

from .models import Finding, sha256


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
                self._f.write(json.dumps({
                    "run": run_id, "ts": time.time(), "sha256": f.digest(),
                    "source": f.source, "url": f.url, "snippet": f.snippet[:300],
                }, ensure_ascii=False) + "\n")
            self._f.flush()
        except Exception:
            pass

    def close(self) -> None:
        if self._f:
            self._f.close()
            self._f = None
