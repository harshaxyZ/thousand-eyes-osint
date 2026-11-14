"""Bluesky actor search by NAME - keyless name -> handle pivot.

Measured 2026-11-14: api.bsky.app/xrpc/app.bsky.actor.searchActors?q=harsha
returns 200 with an actors[] array carrying handle, displayName and did.
The bsky.social appview host returns 401 for the same call, so api.bsky.app is
the working host and is the only one cited.
"""

from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult

SEARCH = "https://api.bsky.app/xrpc/app.bsky.actor.searchActors"


async def bluesky_name(client: Client, seed: str) -> ModuleResult:
    if "@" in seed or len(seed) < 4:
        return ModuleResult(skipped="bluesky_name: needs a person's name")
    tokens = [t for t in seed.lower().split() if len(t) >= 3]
    try:
        data = await client.get_json(SEARCH, params={"q": seed, "limit": 25}, timeout=20.0)
    except Exception as exc:
        return ModuleResult(error="bluesky_name: " + describe(exc))
    actors = (data or {}).get("actors")
    if actors is None:
        return ModuleResult(error="bluesky_name: no actors array - shape changed, not a negative")
    out: list[Finding] = []
    for a in actors:
        handle = str(a.get("handle") or "")
        display = str(a.get("displayName") or "")
        blob = (handle + " " + display).lower()
        if tokens and not all(t in blob for t in tokens):
            continue
        # A NAME match is not an identity match: searching "Harsha N" returns a
        # podcast, a couple's account and unrelated Harshas. This is a candidate
        # to check by hand, reported at handle_only - never a confirmed account.
        out.append(Finding(
            kind="account", source="bluesky_name",
            title="name match (unverified): bsky " + (display or handle)[:44],
            url=SEARCH + "?q=" + handle if handle else SEARCH,
            snippet="handle=" + handle + " displayName=" + display[:60] +
                    " - same person NOT established",
            evidence="handle_only", tier=3, confidence=0.35,
            data={"platform": "bluesky", "value": display, "handle": handle,
                  "attribution": "name match, not identity",
                  "constellation": ["bluesky"]}))
        if len(out) >= 10:
            break
    return ModuleResult(findings=out, checked=max(1, len(actors)))
