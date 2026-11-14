"""Academic records - publications attached to a person's name.

A paper is a signed public record: title, year, institution, sometimes an ORCID.
For anyone who studied or published, this is one of the few places a name turns
into a verifiable, dated fact rather than a guess.
"""

from __future__ import annotations

from ..http import Client, describe
from ..models import Finding, ModuleResult

OPENALEX = "https://api.openalex.org/works"


async def openalex(client: Client, seed: str) -> ModuleResult:
    if "@" in seed or len(seed) < 5:
        return ModuleResult(skipped="openalex: needs a person's name")
    try:
        data = await client.get_json(OPENALEX, params={
            "filter": "raw_author_name.search:" + seed,
            "per-page": 10,
        }, timeout=25.0)
    except Exception as exc:
        return ModuleResult(error="openalex: " + describe(exc))
    if not data:
        return ModuleResult(error="openalex: empty or non-JSON response")
    results = data.get("results") or []
    tokens = [t for t in seed.lower().split() if len(t) >= 3]
    out: list[Finding] = []
    for r in results[:10]:
        authors = [a.get("raw_author_name") or "" for a in (r.get("authorships") or [])
                   for a in [a.get("author") or {}]]
        names = " | ".join(str(a) for a in (r.get("authorships") or [])
                           for a in [a.get("author") or {}])
        blob = (names + " " + str(r.get("display_name") or "")).lower()
        if tokens and not any(t in blob for t in tokens):
            continue
        insts = ", ".join(sorted({(i.get("display_name") or "")
                                  for a in (r.get("authorships") or [])
                                  for i in (a.get("institutions") or [])} - {""})[:2])
        # A name-only match is a NAMESAKE until something else corroborates it.
        # Reporting a stranger's paper as "your publication" is the exact failure
        # this tool exists to prevent, so these carry the weak evidence class.
        out.append(Finding(
            kind="record", source="openalex",
            title="name match (unverified): " + str(r.get("display_name"))[:70],
            url=str(r.get("doi") or r.get("id") or "https://api.openalex.org/works"),
            snippet="year=" + str(r.get("publication_year")) + " institution=" + insts[:80] +
                    " | same name, same person NOT established",
            evidence="handle_only", confidence=0.35, tier=3,
            data={"class": "academic", "value": str(r.get("display_name"))[:120],
                  "attribution": "namesake-possible"}))
    return ModuleResult(findings=out, checked=max(1, len(results)))
