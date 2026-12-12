"""Turn a module's findings into claims (with proofs) and leads (for the graph).

This is the one place that decides what a finding MEANS for the dossier. A module
says "here is a value, from this url, in this body"; the mapping decides which of
the twelve sections that belongs to, and whether the value is also a lead that
should be expanded (a handle to sweep, a name to look up, a domain to inspect).
"""

from __future__ import annotations

import re

from ..identity.claim import Proof
from .taxonomy import section_field
from ..models import handle_of, platform_of

_COUNTRY = re.compile(r"^[A-Z]{2}$")
_TZ = re.compile(r"^[A-Za-z]+/[A-Za-z_]+$")

CLASS_FIELD = {
    "name": "full_name",
    "phone": "phone",
    "account": "account",
    "webmention": "history",
    "breach": "breach",
    "key": "credential",
    "metric": "tech_stack",
    "record": "occupation",
    "domain": "domain_name",
    "pgp": "pgp_key",
}

KIND_FIELD = {
    "account": "account",
    "identity": "full_name",
    "breach": "breach",
    "key": "credential",
    "record": "occupation",
    "exposure": "history",
    "signal": "history",  # generic signals go to history by default
    "domain": "domain_name",
    "pgp": "pgp_key",
    "news": "news_mention",
    "forum": "forum_mention",
}

# Fine-grained source → field routing for new arms
_SOURCE_FIELD = {
    "paste_search": "paste_mention",
    "wayback": "wayback_snapshot",
    "github_orgs": "org_membership",
    "github_social_graph": "interest",
    "reddit_activity": "interest",
    "github_repos_stats": "tech_stack",
    "domain_intel": "domain_name",
    "news_mention_intel": "news_mention",
}


def _geo_field(value: str) -> str:
    v = (value or "").strip()
    if _TZ.match(v):
        return ""
    if _COUNTRY.match(v):
        return "country"
    if v.lower() in ("fixed line or mobile", "mobile", "landline"):
        return ""
    return "city"


def _lead(kind: str, value: str, confidence: float):
    from ..identity.graph import Lead
    value = str(value or "").strip()
    # A "handle" that is an address is not a handle. An arm reporting the seed back as a
    # handle created a handle lead whose value was the email, and the 3029-host sweep then
    # spent 70 seconds sweeping "subject12345@gmail.com" - an address no site answers for -
    # while the real handle the run had already proved was never swept at all.
    if kind == "handle" and "@" in value:
        value = value.split("@")[0]
    return Lead(kind=kind, value=value, confidence=float(confidence or 0.0))


def _attribution(f, seed_type: str, seed_keyed: bool = False) -> str:
    """How much this finding actually attributes to the person.

    The trap this closes: three platforms returning display name "Test" for the handle
    "test" looked like three independent sources agreeing on a NAME, and the dossier
    printed "Full name: Test" for test@example.com. A display name on an account found
    by a HANDLE is the handle's owner, whoever that is - one weak class, never an
    identity. Only an account tied to the email itself carries real attribution.

    seed_keyed=True is set when the user provided a URL for this exact handle — their
    URL is the self-attestation, so findings behave like email-keyed ones.
    """
    cls = str((f.data or {}).get("class") or "")
    is_name_claim = cls == "name" or f.kind == "identity"
    is_keyed = seed_type == "email" or seed_keyed
    if is_name_claim and not is_keyed:
        return "handle_only"
    if f.kind == "breach":
        return "breach"
    if is_keyed:
        return "email_keyed"
    return f.evidence if f.evidence in (
        "body_named", "pgp_uid", "record", "bio_link", "co_activity", "handle_only") else "body_named"


def _is_handle_shaped(value: str, ctx, known=frozenset()) -> bool:
    """A git author name of "harshaxyZ" is the handle, not a person's name.

    Without this, github_commits produced TWO name claims for one address - "harshaxyZ"
    and "Harsha N" - which tied, so the honest tie rule printed neither and a real,
    email-keyed name was lost. A value with no space that is already a known handle for
    this run (or that is lower-case/digit-bearing) is the handle talking, not a name.
    """
    v = str(value or "").strip()
    if not v or " " in v:
        return False
    if v.lower() in known or ctx.graph.get("handle", v) is not None:
        return True
    return bool(re.search(r"[0-9_]", v)) or v == v.lower()


def ingest(ctx, seed: str, module: str, res, seed_type: str = "email") -> int:
    """Write one module's findings into the ledger and the graph. Returns claims added.

    Handles are collected from the whole module FIRST: a module can return the name claim
    before the account claim that proves the same string is a handle, and an order-dependent
    check let 'harshaxyZ' into the name field, where it tied with the real name and the tie
    rule (correctly) printed neither. The dossier then lost a proved name for a whole run.
    """
    # A seed provided as a URL (e.g. instagram.com/handle) means the user confirmed
    # this exact handle — treat it like an email-keyed seed for attribution purposes.
    seed_keyed = str(seed).strip().lower() in getattr(ctx, "email_keyed_handles", set())
    added = 0
    findings = list(getattr(res, "findings", []) or [])
    known_handles = set()
    for f in findings:
        if f.kind == "account" or str((f.data or {}).get("class") or "") == "account":
            h = handle_of(f) or str((f.data or {}).get("value") or "")
            if h:
                known_handles.add(h.strip().lstrip("@").lower())
    for f in findings:
        data = f.data or {}
        cls = str(data.get("class") or "")
        value = str(data.get("value") or "").strip()
        evidence = _attribution(f, seed_type, seed_keyed=seed_keyed)
        art = data.get("avatar_match") or {}
        if (cls == "account" or f.kind == "account") and art:
            evidence = "email_keyed" if art.get("kind") == "gravatar" else "body_named"
        elif (cls == "account" or f.kind == "account") and str(data.get("verified_title") or ""):
            # the candidate survived a fetch of its own page, which named the handle. It is
            # only HIS if the page points back at him; otherwise it is a lead, not a line.
            evidence = "profile_page" if data.get("tied_back") else "handle_only"
        proof = Proof(source=f.source or module, url=f.url or "", snippet=f.snippet or "",
                      evidence=evidence)

        field = CLASS_FIELD.get(cls, "")
        if cls == "geo":
            field = _geo_field(value or str(f.title or ""))
        if not field:
            field = KIND_FIELD.get(f.kind, "")
        # Fine-grained source override: paste_search → paste_mention, etc.
        source_override = _SOURCE_FIELD.get(f.source or module, "")
        if source_override and f.kind != "account":
            field = source_override
        # Arms can embed an explicit target field in data["field"] (e.g. deep_dorks)
        data_field = data.get("field", "")
        if data_field and data_field != "account" and f.kind != "account":
            field = data_field

        if field == "account":
            platform = platform_of(f) or (f.source or module)
            # Socials and professional networks get the sections the brief asks for; the
            # rest stay in the general account list.
            routed = section_field(platform, getattr(ctx, "include_adult", False))
            if not routed:
                continue
            field = routed
            handle = handle_of(f) or value
            if handle and seed_type == "email" and handle.strip().lower() == str(seed).strip().lower():
                # a registration check keyed on the address: the account is real, the
                # "handle" is just the email we asked about, so the line is the platform
                # alone. The section says once that these came from a registration check.
                text = platform
            elif handle:
                text = platform + ": " + handle
            else:
                text = platform
            if ctx.ledger.add(field, text, proof):
                added += 1
            if handle:
                ctx.graph.add(_lead("handle", handle, f.confidence))
                if seed_type == "email":
                    keyset = getattr(ctx, "email_keyed_handles", None)
                    if keyset is not None:
                        keyset.add(handle.strip().lstrip("@").lower())
            # When the account is tied to the email, real_name from the profile is the
            # person's own name — one email-keyed proof is enough to claim it.
            real_name = (data.get("real_name") or "").strip()
            if real_name and evidence == "email_keyed" and not _is_handle_shaped(real_name, ctx, known_handles):
                name_proof = Proof(source=f.source or module, url=f.url or "",
                                   snippet="real_name=" + real_name[:120], evidence="email_keyed")
                if ctx.ledger.add("full_name", real_name, name_proof):
                    added += 1
                    ctx.graph.add(_lead("name", real_name, 0.8))
            continue

        if not value:
            continue
        if field == "breach":
            value = str(f.title or value)[:120]
        if field == "full_name" and _is_handle_shaped(value, ctx, known_handles):
            continue
        if field and ctx.ledger.add(field, value, proof):
            added += 1

        if field == "full_name":
            ctx.graph.add(_lead("name", value, max(0.6, f.confidence)))
        elif field == "phone":
            ctx.graph.add(_lead("phone", value, max(0.6, f.confidence)))
        elif field == "employer":
            ctx.graph.add(_lead("name", value, max(0.6, f.confidence)))
    return added
