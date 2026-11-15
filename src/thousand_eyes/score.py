"""Scoring: attribution (truth) and exposure (identifiability)."""

from __future__ import annotations

import re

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
    # Only CORROBORATED records count as exposure. After the namesake fix, a
    # name-seed record is capped at 0.35 "withheld as namesake-possible" - it may be
    # a different person, so it must not inflate record_exposure. Otherwise the score
    # asserts exposure from data the dossier itself reports as "0 corroborated".
    records = [f for f in findings if f.kind == "record" and f.confidence >= 0.6]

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


_PUBLIC_MAIL_DOMAINS = {
    "gmail.com", "googlemail.com", "yahoo.com", "outlook.com", "hotmail.com",
    "live.com", "msn.com", "icloud.com", "me.com", "proton.me", "protonmail.com",
    "aol.com", "gmx.com", "mail.com", "mail.ru", "yandex.com", "zoho.com",
    "gmx.net", "web.de", "qq.com", "163.com",
}


def _shared_handle(title: str) -> str:
    """The value that links two accounts, extracted from an account title.

    An account confirmed by an email registration ("Pinterest: user@gmail.com")
    shares its REGISTRATION EMAIL, not its mail domain. Returning the domain let
    every gmail confirmed account read as linked to every other via a bogus
    'handle gmail.com' - two different people on gmail would collide. We therefore
    return the full email (so only the SAME email groups), and never return a bare
    public-mail domain as a handle."""
    t = str(title or "")
    m = re.search(r"([A-Za-z0-9_.%+\-]{2,64}@[A-Za-z0-9.\-]+\.[A-Za-z]{2,})", t)
    if m:
        return m.group(1).lower()
    m = re.search(r"([A-Za-z0-9_.\-]{3,40})\s*$", t)
    h = (m.group(1).lower() if m else "")
    if h in _PUBLIC_MAIL_DOMAINS:
        return ""
    return h


def correlate(findings) -> list:
    """Connect the dots: link accounts that share a handle or an evidence anchor.

    Two accounts on different platforms carrying the SAME handle are a
    handle-reuse candidate (0.35), not a proof. Two accounts whose bodies name
    the same real name or the same linked profile get the stronger class. This
    is the only place the tool states that accounts belong together, and it
    always states WHICH evidence earned the link.
    """
    import re
    accts = [f for f in findings if f.kind == "account"]
    by_platform = {}
    for f in accts:
        plat = str((f.data or {}).get("platform") or f.source)
        by_platform.setdefault(plat, []).append(f)

    # 1. handle reuse across platforms (weak, explicit)
    handle_groups = {}
    for f in accts:
        h = _shared_handle(str(f.title or ""))
        if h:
            handle_groups.setdefault(h, set()).add(str((f.data or {}).get("platform") or f.source))
    reuse = [{"handle": h, "platforms": sorted(p)} for h, p in handle_groups.items() if len(p) >= 2]

    # 2. same name appearing from more than one source. A link is only as strong as its
    # WEAKEST contributor: two name-only CANDIDATES ("John Smith" from two directories) are
    # still two different strangers who share a common name. Scoring them 0.95/body_named
    # here would undo the finding-level namesake cap (fix #2/#15) one layer up. So a shared
    # name is 'confirmed' only when EVERY contributing finding is itself confirmed (>=0.6);
    # otherwise the link carries handle_only at the weakest confidence.
    from .models import EVIDENCE_WEIGHT as _WSC
    by_name = {}
    for f in findings:
        if (f.data or {}).get("class") == "name":
            v = str((f.data or {}).get("value") or "").strip()
            if len(v) >= 3:
                by_name.setdefault(v.lower(), []).append(f)
    shared_names = []
    for n, fs in by_name.items():
        srcs = sorted({f.source for f in fs})
        if len(srcs) < 2:
            continue
        if all(f.confidence >= 0.6 for f in fs):
            shared_names.append({"name": n, "sources": srcs, "evidence": "body_named", "score": 0.95})
        else:
            weakest = min((f.confidence for f in fs), default=_WSC["handle_only"])
            shared_names.append({"name": n, "sources": srcs, "evidence": "handle_only",
                                 "score": min(weakest, _WSC["handle_only"])})

    links = []
    for r in reuse:
        links.append({"type": "handle_reuse", "value": r["handle"],
                      "platforms": r["platforms"], "evidence": "handle_only", "score": 0.35})
    for n in shared_names:
        links.append({"type": "shared_name", "value": n["name"],
                      "sources": n["sources"], "evidence": n["evidence"], "score": n["score"]})
    links.sort(key=lambda x: -x["score"])
    return {"links": links, "platforms_seen": sorted(by_platform), "reuse_count": len(reuse)}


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
