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


def main():
    wmn = set()
    p = os.path.join(os.path.expanduser("~"), ".thousand-eyes", "wmn-data.json")
    if os.path.exists(p):
        d = json.load(open(p))
        for s in (d.get("sites") or []):
            u = str(s.get("uri_check") or "")
            if u:
                wmn.add(_host(u))

    sh = {_host(r["url"]) for r in sherlock_sweep._load_rules() if r.get("url")}

    spec = importlib.util.find_spec("maigret")
    mh = set()
    if spec and spec.origin:
        p = os.path.join(os.path.dirname(spec.origin), "resources", "data.json")
        if os.path.exists(p):
            d = json.load(open(p))
            for name, rule in (d.get("sites") or d).items():
                if not isinstance(rule, dict) or rule.get("disabled"):
                    continue
                url = str(rule.get("url") or "")
                if "{username}" not in url and "%s" not in url:
                    continue
                ct = rule.get("checkType")
                if ct == "message":
                    ps = rule.get("presenseStrs") or []
                    if isinstance(ps, str):
                        ps = [ps]
                    if not [x for x in ps if x]:
                        continue
                elif ct != "status_code":
                    continue
                mh.add(_host(url))

    union = wmn | sh | mh
    print("wmn hosts:            ", len(wmn))
    print("sherlock hosts:       ", len(sh))
    print("maigret-checkable:    ", len(mh))
    print("dedup union:          ", len(union))
    print("maigret net-new:      ", len(mh - (wmn | sh)))
    target = int(os.environ.get("TE_TARGET", "3000"))
    print("target:", target, "->", "MET" if len(union) >= target else "SHORT")


if __name__ == "__main__":
    main()