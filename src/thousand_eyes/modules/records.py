"""Records arm - public registries, keyless, worldwide."""

from __future__ import annotations

import asyncio

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def wikidata(client: Client, seed: str) -> ModuleResult:
    url = "https://www.wikidata.org/w/api.php"
    try:
        data = await client.get_json(url, params={"action": "wbsearchentities", "search": seed,
                                                  "language": "en", "format": "json", "limit": 5})
    except Exception as exc:
        return ModuleResult(error="wikidata: " + describe(exc))
    out = []
    for hit in (data or {}).get("search") or []:
        out.append(Finding(kind="record", source="wikidata", title="Wikidata: " + str(hit.get("label")),
                           url="https://www.wikidata.org/wiki/" + str(hit.get("id")),
                           snippet=str(hit.get("description") or "")[:160], tier=3,
                           data={"class": "wikidata", "id": hit.get("id")}))
    return ModuleResult(findings=out)


async def opensanctions(client: Client, seed: str) -> ModuleResult:
    url = "https://api.opensanctions.org/search/default"
    try:
        data = await client.get_json(url, params={"q": seed, "limit": 5})
    except Exception as exc:
        return ModuleResult(error="opensanctions: " + describe(exc))
    out = []
    for r in (data or {}).get("results") or []:
        names = ", ".join(((r.get("properties") or {}).get("name") or [])[:2])
        out.append(Finding(kind="record", source="opensanctions",
                           title="watchlist: " + str(r.get("caption") or names or "hit"),
                           url="https://www.opensanctions.org/entities/" + str(r.get("id")) + "/",
                           snippet="schema=" + str(r.get("schema")) + " names=" + names[:120],
                           tier=1, data={"class": "sanctions", "value": names}))
    return ModuleResult(findings=out)


async def gleif(client: Client, seed: str) -> ModuleResult:
    url = "https://api.gleif.org/api/v1/lei-records"
    try:
        data = await client.get_json(url, params={"filter[fulltext]": seed, "page[size]": 3})
    except Exception as exc:
        return ModuleResult(error="gleif: " + describe(exc))
    out = []
    for r in (data or {}).get("data") or []:
        entity = ((r.get("attributes") or {}).get("entity") or {})
        legal = (entity.get("legalName") or {}).get("name") or ""
        out.append(Finding(kind="record", source="gleif", title="legal entity: " + str(legal),
                           url="https://api.gleif.org/api/v1/lei-records/" + str(r.get("id")),
                           snippet="LEI=" + str(r.get("id")) + " legalName=" + str(legal)[:80],
                           tier=3, data={"class": "company", "value": legal}))
    return ModuleResult(findings=out)


async def orcid(client: Client, seed: str) -> ModuleResult:
    url = "https://pub.orcid.org/v3.0/expanded-search/"
    try:
        resp = await client.get(url, params={"q": seed}, headers={"Accept": "application/json"})
    except Exception as exc:
        return ModuleResult(error="orcid: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult(error="orcid: status " + str(resp.status_code))
    try:
        data = resp.json()
    except Exception:
        return ModuleResult(error="orcid: non-JSON")
    # A record is only ours if the returned name actually carries the seed.
    # ORCID fuzzy-matches hard: without this check it returns strangers' profiles.
    tokens = [t for t in re.split(r"[^a-z0-9]+", seed.lower()) if len(t) >= 3 and t not in ("gmail", "com", "mail")]
    out = []
    for r in (data.get("expanded-result") or [])[:10]:
        given = str(r.get("given-names") or "")
        family = str(r.get("family-names") or "")
        blob = (given + " " + family).lower()
        if not tokens or not any(t in blob for t in tokens):
            continue
        name = (given + " " + family).strip()
        inst = ", ".join((r.get("institution-name") or [])[:2])
        out.append(Finding(kind="record", source="orcid", title="academic: " + name,
                           url="https://orcid.org/" + str(r.get("orcid-id")),
                           snippet="ORCID=" + str(r.get("orcid-id")) + " institution=" + inst[:80],
                           tier=2, data={"class": "academic", "value": name}))
    return ModuleResult(findings=out)


async def gdelt(client: Client, seed: str) -> ModuleResult:
    url = "https://api.gdeltproject.org/api/v2/doc/doc"
    params = {"query": '"' + seed + '"', "mode": "artlist", "maxrecords": 10, "format": "json"}
    # GDELT rate-limits hard (429). Two spaced attempts, then report the gap honestly.
    resp = None
    for attempt in range(2):
        try:
            resp = await client.get(url, params=params, cache=False, timeout=20.0)
        except Exception as exc:
            if attempt:
                return ModuleResult(error="gdelt: " + describe(exc))
            await asyncio.sleep(3.0)
            continue
        if resp.status_code == 200:
            break
        if attempt == 0:
            await asyncio.sleep(4.0)
    if resp is None or resp.status_code != 200:
        code = "no response" if resp is None else "status " + str(resp.status_code)
        return ModuleResult(error="gdelt: " + code + " (rate limited from this IP; retry later)")
    try:
        data = resp.json()
    except Exception:
        return ModuleResult()
    out = []
    for a in (data.get("articles") or [])[:10]:
        out.append(Finding(kind="exposure", source="gdelt", title="news: " + str(a.get("title"))[:100],
                           url=str(a.get("url")), snippet=str(a.get("seendate")) + " " + str(a.get("domain")),
                           tier=3, data={"class": "news"}))
    return ModuleResult(findings=out)


async def courtlistener(client: Client, seed: str) -> ModuleResult:
    url = "https://www.courtlistener.com/api/rest/v4/search/"
    try:
        resp = await client.get(url, params={"q": seed, "type": "o"}, timeout=25.0)
    except Exception as exc:
        return ModuleResult(error="courtlistener: " + describe(exc))
    if resp.status_code != 200:
        return ModuleResult(error="courtlistener: status " + str(resp.status_code))
    try:
        data = resp.json()
    except Exception:
        return ModuleResult(error="courtlistener: non-JSON")
    out = []
    for r in (data.get("results") or [])[:5]:
        out.append(Finding(kind="record", source="courtlistener", title="case: " + str(r.get("caseName"))[:100],
                           url="https://www.courtlistener.com" + str(r.get("absolute_url") or ""),
                           snippet="court=" + str(r.get("court")) + " filed=" + str(r.get("dateFiled")),
                           tier=2, data={"class": "court"}))
    return ModuleResult(findings=out)
