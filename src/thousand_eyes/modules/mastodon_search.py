"""Mastodon account search by NAME - keyless, federated.

Measured 2026-11-14: mastodon.social/api/v2/search?q=harsha&type=accounts
returns 200 with accounts[] carrying username, acct, display_name and avatar.
That is a name -> handle pivot, the same class as bluesky_name, and it reaches
the fediverse where most username tools never look.
"""

from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult

SEARCH = "https://mastodon.social/api/v2/search"


async def mastodon_search(client: Client, seed: str) -> ModuleResult:
    if "@" in seed or len(seed) < 4:
        return ModuleResult(skipped="mastodon_search: needs a person's name")
    tokens = [t for t in seed.lower().split() if len(t) >= 3]
    try:
        data = await client.get_json(SEARCH, params={"q": seed, "type": "accounts", "limit": 20},
                                     timeout=20.0)
    except Exception as exc:
        return ModuleResult(error="mastodon_search: " + describe(exc))
    accounts = (data or {}).get("accounts")
    if accounts is None:
        return ModuleResult(error="mastodon_search: no accounts array - shape changed, not a negative")
    out: list[Finding] = []
    for a in accounts:
        acct = str(a.get("acct") or "")
        display = str(a.get("display_name") or "")
        blob = (acct + " " + display).lower()
        if tokens and not any(t in blob for t in tokens):
            continue
        # A NAME match is a candidate, not a confirmed account (see bluesky_name).
        out.append(Finding(
            kind="account", source="mastodon_search",
            title="name match (unverified): mastodon " + (display or acct)[:42],
            url=SEARCH + "?q=" + acct if acct else SEARCH,
            snippet="acct=" + acct + " display_name=" + display[:56] +
                    " - same person NOT established",
            evidence="handle_only", tier=3, confidence=0.35,
            data={"platform": "mastodon", "value": display, "acct": acct,
                  "attribution": "name match, not identity",
                  "constellation": ["mastodon"]}))
        if len(out) >= 10:
            break
    return ModuleResult(findings=out, checked=max(1, len(accounts)))
