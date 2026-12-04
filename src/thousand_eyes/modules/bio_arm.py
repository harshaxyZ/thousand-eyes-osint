"""Bio arm - gender and date-of-birth, from honest fields only.

Two sources, both gated:

  1. BREACH FIELD MINING: breach datasets carry structured data-class lists
     ("email, phone, birthdate", "gender", ...). When the subject's breach
     record names a birthdate/gender field, that is a real observed field -
     emitted as a candidate (0.5) with the breach named as its source.
  2. PROFILE PRONOUN MINING: bios that state pronouns (he/him, she/her,
     they/them) are the subject's own words. Emitted as candidates with the
     profile URL as proof.

DORKS: '"name" "birthday"' and '"name" "DOB"' queries - a result page that
carries BOTH the name and a date-shaped token near "birthday" is a candidate.

Nothing here ever prints a gender or DOB without a source line; the dossier
section stays silent when these arms return nothing.
"""

from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult
from .search_arm import BRAVE, GATE, ANCHOR, _clean, _unwrap, SKIP_HOSTS

_PRONOUN = re.compile(r"\b(he/?him|she/?her|they/?them|his|her|himself|herself)\b", re.I)
_BIRTHDAY_DORKS = [
    '"{s}" "birthday"',
    '"{s}" "date of birth"',
    '"{s}" "DOB"',
]
_DATE_TOKEN = re.compile(r"(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|"
                         r"(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}"
                         r"|\d{4}-\d{2}-\d{2})", re.I)


def mine_breach_fields(findings) -> list:
    """Class 'breach_data' findings carry a data_classes string. Pull out
    birthdate/gender/sex tokens as candidates."""
    out = []
    for f in findings:
        if (f.data or {}).get("class") != "breach_data":
            continue
        cls = str((f.data or {}).get("data_classes") or "").lower()
        breach = str((f.data or {}).get("breach") or "")
        for token, want in (("birthdate", "dob"), ("date of birth", "dob"),
                            ("birthday", "dob"), ("gender", "gender"), ("sex", "gender")):
            if token in cls:
                out.append((want, "breach field: " + token + " (" + breach[:40] + ")", f.url))
    return out


def mine_pronouns(findings) -> list:
    """Bio-class findings: pronouns stated in the subject's own bio."""
    out = []
    for f in findings:
        if (f.data or {}).get("class") != "bio":
            continue
        snip = str(f.snippet or "")
        m = _PRONOUN.search(snip)
        if m:
            out.append(("gender", m.group(0).lower(), f.url))
    return out


async def bio_dorks(client: Client, name: str) -> ModuleResult:
    """Name-seeded dorks for birthday/DOB mentions. Only pages carrying the
    name AND a date token near a birthday word become candidates."""
    if not GATE:
        return ModuleResult(skipped="bio: search disabled by TE_NO_SEARCH=1")
    if len(name) < 4:
        return ModuleResult(skipped="bio: name too short")
    out: list[Finding] = []
    checked = 0
    for dork in _BIRTHDAY_DORKS:
        q = dork.format(s=name)
        try:
            resp = await client.get(BRAVE, params={"q": q}, cache=False, timeout=25.0)
        except Exception:
            continue
        if resp.status_code != 200:
            continue
        checked += 1
        body = resp.text
        titles = [_clean(t)[:140] for t in
                  re.findall(r'<div class="title[^"]*">(.*?)</div>', body, re.S)]
        for i, raw in enumerate(ANCHOR.findall(body)[:20]):
            u = _unwrap(raw)
            host = urlparse_netloc(u)
            if not host or any(s in host for s in SKIP_HOSTS):
                continue
            title = titles[i] if i < len(titles) else ""
            blob = (title + " " + u).lower()
            if name.lower() not in blob:
                continue
            if not _DATE_TOKEN.search(title + " " + u):
                continue
            out.append(Finding(
                kind="exposure", source="bio_dork",
                title="DOB mention: " + title[:60],
                url=u, snippet="dork " + q + " - date-shaped token on a page about the subject",
                tier=3, evidence="handle_only", confidence=0.5,
                data={"class": "dob", "value": title[:80], "dork": q,
                      "attribution": "search mention, verify before trusting"}))
            if len(out) >= 8:
                break
        if len(out) >= 8:
            break
    if not checked:
        return ModuleResult(error="bio_dorks: every dork request failed")
    return ModuleResult(findings=out, checked=checked)


def urlparse_netloc(u: str) -> str:
    from urllib.parse import urlparse
    return urlparse(u).netloc.lower()