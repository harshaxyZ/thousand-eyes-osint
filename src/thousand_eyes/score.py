"""Scoring: attribution (truth) and exposure (identifiability)."""

from __future__ import annotations

from .models import truth_score

_WEIGHTS = {
    "breach_spread": 30,
    "anchor_count": 25,
    "handle_uniqueness": 20,
    "contact_exposure": 15,
    "record_exposure": 10,
}


def handle_uniqueness(found_sites: int, checked_sites: int) -> float:
    if checked_sites <= 0:
        return 0.0
    ratio = max(found_sites, 0) / checked_sites
    if ratio <= 0:
        return 0.0
    return max(0.0, min(1.0, 1.0 - (ratio ** 0.5)))


def identifiability(findings, sites_checked: int, sites_found: int) -> dict:
    breaches = {f.data.get("breach") for f in findings if f.kind == "breach" and f.data.get("breach")}
    anchors = [f for f in findings if f.kind in ("account", "identity") and f.confidence >= 0.6]
    contact = [f for f in findings if f.kind in ("signal", "exposure") and f.data.get("class") in ("phone", "address")]
    records = [f for f in findings if f.kind == "record"]

    parts = {
        "breach_spread": min(1.0, len(breaches) / 5.0),
        "anchor_count": min(1.0, len(anchors) / 8.0),
        "handle_uniqueness": handle_uniqueness(sites_found, sites_checked),
        "contact_exposure": min(1.0, len(contact) / 2.0),
        "record_exposure": min(1.0, len(records) / 2.0),
    }
    score = 0.0
    for k, v in parts.items():
        score += _WEIGHTS[k] * v
    score = round(min(100.0, score), 1)

    fixes = []
    if breaches:
        fixes.append((25, "Change the password on any account sharing this email; check the stealer-log hit first."))
    if parts["anchor_count"] >= 0.5:
        fixes.append((18, "Delete or decouple accounts you no longer use - each one is a doorway."))
    if parts["contact_exposure"] >= 0.5:
        fixes.append((15, "Remove the phone number from public profiles and marketplace listings."))
    if parts["record_exposure"] >= 0.5:
        fixes.append((10, "Ask the site hosting your document to remove or redact it."))
    if parts["handle_uniqueness"] >= 0.6:
        fixes.append((12, "Use a unique handle per platform so one name cannot be swept everywhere."))
    fixes.sort(reverse=True)

    return {
        "score": score,
        "parts": {k: round(v, 2) for k, v in parts.items()},
        "anchors": len(anchors),
        "breaches": len(breaches),
        "fixes": fixes,
        "verdict": _verdict(score, len(anchors)),
    }


def _verdict(score: float, anchors: int) -> str:
    if score >= 80:
        band = "SEVERELY exposed"
    elif score >= 60:
        band = "highly exposed"
    elif score >= 40:
        band = "moderately exposed"
    elif score >= 20:
        band = "lightly exposed"
    else:
        band = "well contained"
    return band + " - an attacker needs 2 independent anchors to identify you; this run found " + str(anchors) + "."


def constellation(findings) -> list:
    classes: dict = {}
    for f in findings:
        if f.kind != "account":
            continue
        for g in (f.data.get("constellation") or []):
            classes.setdefault(str(g), []).append(f.evidence)
    out = [{"cluster": g, "size": len(evs), "score": truth_score(evs), "evidence": sorted(set(evs))}
           for g, evs in classes.items()]
    out.sort(key=lambda r: (-r["score"], -r["size"]))
    return out
