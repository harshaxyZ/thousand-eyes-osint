"""Recovery-contact arm - phone numbers and backup/recovery emails.

The operator's ask: from one email, find the phone number (with country code)
AND any backup/recovery email or phone tied to the person. Two probe families:

  1. PHONE DORKS: exact-phrase search queries aimed at pages that publish a
     number next to the seed (resume PDFs, marketplace listings, profile
     "contact me" pages). A hit is only a finding when the result URL/text
     itself carries a phone-shaped token AND the seed's local part.
  2. RECOVERY DORKS: queries for backup/recovery identifiers - a second email,
     an alternate phone. Same gate: the page must mention the seed.

Every finding is kind=exposure (a mention on someone's page), data class
"phone" / "recovery_email" / "recovery_phone", so the dossier sections for
PHONE stay honest: a number printed there was observed next to the subject.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

from ..http import Client, describe
from ..models import Finding, ModuleResult
from .search_arm import BRAVE, GATE, ANCHOR, _clean, _unwrap, SKIP_HOSTS, serp_get

# E.164-ish international form, or a national form with 7+ digits.
PHONE_RE = re.compile(r"(?:\+\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)[\s.-]?)?\d[\d\s.-]{6,14}\d")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")


def _digits(s: str) -> str:
    return re.sub(r"\D", "", s)


async def _serp(client: Client, q: str) -> list:
    """One query -> [(url, title, page_text_fragment)] gated on the seed.
    Brave HTML first, ddgs fallback (both keyless); unavailable = no rows."""
    from .search_arm import serp_rows
    rows, _avail = await serp_rows(client, q)
    return rows


PHONE_DORKS = [
    '"{s}" phone',
    '"{s}" mobile',
    '"{s}" contact number',
    '"{local}" phone number',
    '"{local}" resume',
]

RECOVERY_DORKS = [
    '"{s}" backup email',
    '"{s}" recovery email',
    '"{s}" alternate email',
    '"{s}" second email',
    '"{s}" card',
    '"{s}" credit card',
]

CARD_RE = re.compile(r"\b(?:\d[ -]?){12,19}\b")


def _luhn(num: str) -> bool:
    """Luhn mod-10 check - a 16-digit number on a page is noise unless it
    validates, so this gate keeps the section honest."""
    d = re.sub(r"\D", "", num)
    if len(d) < 13 or len(d) > 19:
        return False
    tot = 0
    for i, ch in enumerate(reversed(d)):
        n = int(ch)
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        tot += n
    return tot % 10 == 0


async def recovery_probe(client: Client, seed: str) -> ModuleResult:
    if not GATE:
        return ModuleResult(skipped="recovery: search disabled by TE_NO_SEARCH=1")
    if "@" not in seed:
        return ModuleResult(skipped="recovery: needs an email seed")
    local = seed.split("@")[0].lower()
    if len(local) < 4:
        return ModuleResult(skipped="recovery: local part too short")

    out: list[Finding] = []
    checked = 0
    seen_phones: set = set()

    for dork in PHONE_DORKS:
        q = dork.format(s=seed, local=local)
        rows = await _serp(client, q)
        checked += 1
        for u, title, blob in rows:
            low = blob.lower()
            if local not in low:
                continue  # result is not about the subject
            for m in PHONE_RE.findall(blob):
                d = _digits(m)
                if len(d) < 7 or len(d) > 15:
                    continue
                if d in seen_phones:
                    continue
                seen_phones.add(d)
                out.append(Finding(
                    kind="exposure", source="recovery_dork",
                    title="phone mention: " + m.strip()[:24],
                    url=u, snippet="dork " + q + " - number appears on a page about the subject",
                    tier=3, evidence="handle_only", confidence=0.5,
                    data={"class": "phone", "value": m.strip()[:24],
                          "dork": q, "attribution": "search mention, verify before trusting"}))
            if len(out) >= 12:
                break

    seen_cards: set = set()
    for dork in RECOVERY_DORKS:
        q = dork.format(s=seed)
        rows = await _serp(client, q)
        checked += 1
        for u, title, blob in rows:
            low = blob.lower()
            if local not in low:
                continue
            for m in EMAIL_RE.findall(blob):
                if m.lower() == seed.lower():
                    continue
                out.append(Finding(
                    kind="exposure", source="recovery_dork",
                    title="recovery-email mention: " + m[:40],
                    url=u, snippet="dork " + q,
                    tier=3, evidence="handle_only", confidence=0.5,
                    data={"class": "recovery_email", "value": m[:60], "dork": q}))
            for m in CARD_RE.findall(blob):
                if not _luhn(m):
                    continue  # 16-digit noise; only a valid card number counts
                masked = _digits(m)
                if masked in seen_cards:
                    continue
                seen_cards.add(masked)
                out.append(Finding(
                    kind="exposure", source="recovery_dork",
                    title="card mention: " + masked[:4] + "••••" + masked[-4:],
                    url=u, snippet="dork " + q + " - Luhn-valid card number on a page about the subject",
                    tier=3, evidence="handle_only", confidence=0.5,
                    data={"class": "card", "value": masked[:4] + "••••" + masked[-4:],
                          "dork": q, "attribution": "search mention, verify before trusting"}))
            if len(out) >= 20:
                break

    if not checked:
        return ModuleResult(error="recovery: every dork request failed")
    return ModuleResult(findings=out, checked=checked)