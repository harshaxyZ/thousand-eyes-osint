"""Corroboration and conflict detection.

One source saying name=X is a claim. Two independent sources agreeing is
intelligence. Two sources disagreeing is the most valuable output: either
a namesake collision (audit drifted onto a stranger who shares the identifier)
or an identity change (rename, relocation, employer change).

Rules:
  - Only findings at confidence >= 0.6 may corroborate (candidates never do).
  - Two agreeing findings from the SAME source are one source, not two.
  - Generic tokens (none/admin/user/test) are noise, dropped before corroborating.
  - Names compare as (first, last) so middle names and initials do not split one identity.
  - This module never creates a finding; it re-ranks and groups existing ones.
"""

from __future__ import annotations

import re
import unicodedata

EXCLUSIVE = {"name", "dob", "birthday", "gender", "phone", "mail"}
MULTI = {"employer", "geo", "url", "bio", "role", "academic", "handle", "interest"}

NOISE = {
    "", "-", "--", "?", "na", "n a", "none", "null", "nil", "unknown",
    "undefined", "user", "users", "admin", "administrator", "root", "test",
    "testing", "anonymous", "anon", "default", "public", "private", "home",
    "earth", "world", "global", "local", "localhost", "example", "sample",
    "tbd", "not set", "not provided", "private profile", "no name", "unnamed",
}

PUBLIC_MAIL = {
    "gmail.com", "googlemail.com", "yahoo.com", "ymail.com", "hotmail.com",
    "outlook.com", "live.com", "msn.com", "icloud.com", "me.com", "mac.com",
    "aol.com", "protonmail.com", "proton.me", "pm.me", "gmx.com", "gmx.de",
    "mail.com", "yandex.com", "yandex.ru", "zoho.com", "fastmail.com",
    "tutanota.com", "tuta.io", "hey.com", "qq.com", "163.com", "126.com",
}

LEGAL_SUFFIX = re.compile(
    r"\b(inc|llc|ltd|limited|corp|corporation|co|gmbh|ag|sa|sas|bv|nv|pty|plc|"
    r"holdings?|group|labs?|technologies?|software|solutions|systems|services|"
    r"ventures|capital|partners|associates|consulting)\b\.?",
    re.IGNORECASE,
)


def _squash(text):
    t = unicodedata.normalize("NFKD", str(text or ""))
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = t.casefold()
    t = re.sub(r"[^\w\s@.+-]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def _name_key(value):
    raw = str(value or "")
    if "," in raw:
        last, _, first = raw.partition(",")
        raw = first + " " + last
    parts = [p for p in _squash(raw).split() if len(p) > 1]
    if len(parts) >= 2:
        return parts[0] + " " + parts[-1]
    return parts[0] if parts else ""


def _digits(value):
    d = re.sub(r"\D", "", str(value or ""))
    return d[-10:] if len(d) >= 10 else d


def _date_key(value):
    v = str(value or "").strip()
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", v)
    if m:
        return "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3)))
    m = re.search(r"(\d{1,2})[/.](\d{1,2})[/.](\d{4})", v)
    if m:
        a, b, y = int(m.group(1)), int(m.group(2)), m.group(3)
        d_val, mo = (a, b) if a > 12 else (b, a)
        return "%s-%02d-%02d" % (y, mo, d_val)
    m = re.search(r"\b(19|20)\d{2}\b", v)
    return m.group(0) if m else _squash(v)


def _host_key(value):
    v = str(value or "").strip().lower()
    v = re.sub(r"^[a-z]+://", "", v)
    v = v.split("/")[0].split("?")[0]
    return re.sub(r"^(www|m|mobile|amp)\.", "", v)


def _employer_key(value):
    v = LEGAL_SUFFIX.sub(" ", _squash(value))
    return re.sub(r"\s+", " ", v).strip()


def norm_value(cls, value):
    cls = (cls or "").lower()
    if cls == "name":
        return _name_key(value)
    if cls in ("dob", "birthday"):
        return _date_key(value)
    if cls in ("phone", "tel"):
        return _digits(value)
    if cls in ("url", "domain"):
        return _host_key(value)
    if cls == "employer":
        return _employer_key(value)
    if cls == "mail":
        v = _squash(value)
        local, _, dom = v.partition("@")
        if dom in PUBLIC_MAIL:
            local = local.replace(".", "").split("+")[0]
        return local + ("@" + dom if dom else "")
    return _squash(value)


def is_noise(cls, value, seed=""):
    v = _squash(str(value or ""))
    if not v or v in NOISE:
        return True
    if len(v) < 2:
        return True
    seed_parts = set(_squash(seed).split())
    if seed_parts and v in seed_parts and len(v) < 5:
        return True
    return False


def corroborate(findings, seed=""):
    """Group verified facts by class+value and name the sources behind each.

    Returns a dict with:
      facts:          [{class, value, norm, sources, count, confidence, corroborated, urls}]
      conflicts:      [{class, values: [{value, sources, confidence}]}]
      summary:        {class: n_facts}
      promoted:       how many facts earned corroboration (count >= 2)
      conflicts_count: n
    """
    by_class = {}
    for f in findings:
        data = f.data or {}
        cls = str(data.get("class") or "").strip().lower()
        if not cls:
            continue
        raw = str(data.get("value") or "").strip()
        if not raw or is_noise(cls, raw, seed):
            continue
        if f.confidence < 0.6:
            continue
        key = norm_value(cls, raw)
        if not key or is_noise(cls, key, seed):
            continue
        bucket = by_class.setdefault((cls, key), {
            "class": cls, "value": raw, "norm": key,
            "sources": set(), "urls": [], "confidences": [],
        })
        bucket["sources"].add(f.source or "?")
        bucket["confidences"].append(f.confidence)
        if f.url and f.url not in bucket["urls"] and len(bucket["urls"]) < 5:
            bucket["urls"].append(f.url)

    facts = []
    for b in by_class.values():
        n = len(b["sources"])
        base = max(b["confidences"]) if b["confidences"] else 0.6
        conf = min(0.99, base + 0.08 * (n - 1)) if n > 1 else base
        facts.append({
            "class": b["class"], "value": b["value"], "norm": b["norm"],
            "sources": sorted(b["sources"]), "count": n,
            "confidence": round(conf, 3), "corroborated": n >= 2,
            "urls": b["urls"],
        })
    facts.sort(key=lambda x: (-x["count"], -x["confidence"], x["class"]))

    grouped = {}
    for f in facts:
        grouped.setdefault(f["class"], []).append(f)

    conflicts = []
    for cls, fs in grouped.items():
        if cls not in EXCLUSIVE or len(fs) < 2:
            continue
        conflicts.append({
            "class": cls,
            "values": [{"value": f["value"], "sources": f["sources"],
                        "confidence": f["confidence"]} for f in fs[:4]],
        })

    summary = {}
    for f in facts:
        summary[f["class"]] = summary.get(f["class"], 0) + 1

    return {
        "facts": facts,
        "conflicts": conflicts,
        "summary": summary,
        "promoted": sum(1 for f in facts if f["corroborated"]),
        "conflicts_count": len(conflicts),
    }
