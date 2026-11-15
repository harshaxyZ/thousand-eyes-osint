"""Phone arm - offline libphonenumber metadata (keyless, no network, cannot fabricate).

A phone number's E.164 form DETERMINES a small set of facts: its country, the geographic
region its range is assigned to, the timezones that range spans, its line type (mobile /
fixed line / VoIP), and the carrier the range was ORIGINALLY assigned to. These come from
Google's libphonenumber metadata (the `phonenumbers` package) with NO request to the target
and NO subscriber lookup - so they are facts about the NUMBER, not claims about the person.

Honesty: carrier/region are properties of a RANGE, not proof of the current owner or their
location. The finding titles say "range" and every one is tagged attribution="number-range
metadata, not a subscriber lookup" so the dossier never reads as "this person lives here".
An invalid/unparseable number returns a GAP with the parse error - never a guess.
"""

from __future__ import annotations

from ..models import Finding, ModuleResult

try:
    import phonenumbers
    from phonenumbers import carrier as _carrier, geocoder as _geocoder, timezone as _timezone
    _OK = True
except Exception:  # pragma: no cover - optional dep
    _OK = False

_LINE = {0: "fixed line", 1: "mobile", 2: "fixed line or mobile", 3: "toll free",
         4: "premium rate", 5: "shared cost", 6: "VoIP", 7: "personal number",
         8: "pager", 9: "universal access", 10: "voicemail"}


def parse(seed: str):
    """Return (number, None) or (None, gap-reason). Region defaults to None (needs +CC)."""
    if not _OK:
        return None, "phone: libphonenumber not installed (pip install 'thousand-eyes[phone]')"
    s = (seed or "").strip()
    if not s:
        return None, "phone: empty input"
    try:
        n = phonenumbers.parse(s, None)
    except Exception as exc:
        return None, "phone: could not parse number (" + type(exc).__name__ + ")"
    if not phonenumbers.is_possible_number(n):
        return None, "phone: not a possible number for its region"
    if not phonenumbers.is_valid_number(n):
        return None, "phone: not a valid number (fail checksum/length) for " + \
            str(phonenumbers.region_code_for_number(n) or "?")
    return n, None


def _f(title, value, cls, n):
    return Finding(kind="identity", source="phone_meta", title=title, url="",
                   snippet=str(value)[:160], tier=2, confidence=1.0, evidence="body_named",
                   data={"class": cls, "value": str(value)[:200],
                         "attribution": "number-range metadata, not a subscriber lookup",
                         "e164": phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.E164)})


async def phone_meta(client, seed: str) -> ModuleResult:
    n, gap = parse(seed)
    if n is None:
        return ModuleResult(skipped=gap)
    out = []
    e164 = phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.E164)
    intl = phonenumbers.format_number(n, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
    out.append(_f("phone (E.164)", e164, "phone", n) )  # the normalized number itself
    region = phonenumbers.region_code_for_number(n)
    if region:
        out.append(_f("phone country", region, "geo", n))
    try:
        geo = _geocoder.description_for_number(n, "en")
        if geo:
            out.append(_f("phone region (range geography)", geo, "geo", n))
    except Exception:
        pass
    try:
        car = _carrier.name_for_number(n, "en")
        if car:
            out.append(_f("phone carrier (original range assignee)", car, "employer", n))
    except Exception:
        pass
    try:
        tzs = _timezone.time_zones_for_number(n)
        tzs = [t for t in tzs if t and t != "Etc/Unknown"]
        if tzs:
            out.append(_f("phone timezone(s)", ", ".join(tzs), "geo", n))
    except Exception:
        pass
    lt = _LINE.get(phonenumbers.number_type(n))
    if lt:
        out.append(_f("phone line type", lt, "phone", n))
    # the formatted form is a convenience, not a separate fact
    out.append(_f("phone (international format)", intl, "phone", n))
    return ModuleResult(findings=out)
