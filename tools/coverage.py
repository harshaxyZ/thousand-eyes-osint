"""Coverage proof: count dedup'd platform hosts across the three verified datasets.

Run: .venv/bin/python tools/coverage.py
Prints wmn / sherlock / maigret-checkable host counts and the dedup union.
Target from the operator: 3000-4000 platform accounts checked. Verified rules
alone (no padding) must reach 3000+ distinct hosts.
"""

import importlib.util
import json
import os
import sys
from urllib.parse import urlparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from thousand_eyes.modules import sherlock_sweep  # noqa: E402


def _host(u):
    return urlparse(u).netloc.lower().replace("www.", "")


def compute():
    """Return the coverage counts as a dict. Importable so the run summary can
    cite the proof; the CLI main() prints it."""
    wmn = set()
    p = os.path.join(os.path.expanduser("~"), ".thousand-eyes", "wmn-data.json")
    if os.path.exists(p):
        d = json.load(open(p))
        for s in (d.get("sites") or []):
            u = str(s.get("uri_check") or "")
            if u:
                wmn.add(_host(u))

    sh = {_host(r["url"]) for r in sherlock_sweep._load_rules() if r.get("url")}

    # use the sweep's own normaliser so this proof can never drift from what
    # the sweep actually probes
    from thousand_eyes.modules import maigret_sweep
    mh = {_host(r["url"]) for r in maigret_sweep._load_rules() if r.get("url")}

    union = wmn | sh | mh
    return {
        "wmn": len(wmn), "sherlock": len(sh), "maigret": len(mh),
        "union": len(union), "net_new": len(mh - (wmn | sh)),
        "target": int(os.environ.get("TE_TARGET", "3000")),
    }


def main():
    c = compute()
    print("wmn hosts:            ", c["wmn"])
    print("sherlock hosts:       ", c["sherlock"])
    print("maigret-checkable:    ", c["maigret"])
    print("dedup union:          ", c["union"])
    print("maigret net-new:      ", c["net_new"])
    print("target:", c["target"], "->", "MET" if c["union"] >= c["target"] else "SHORT")


if __name__ == "__main__":
    main()