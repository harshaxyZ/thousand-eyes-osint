"""Records arm - public registries, keyless, worldwide."""

from __future__ import annotations

import asyncio

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


def _name_tokens(seed: str) -> list:
    return [t for t in re.split(r"[^a-z0-9]+", seed.lower())
            if len(t) >= 3 and t not in ("gmail", "com", "net", "org", "mail", "the", "and")]


def _name_specific(seed: str) -> bool:
    # Two or more meaningful tokens is a plausible full name. A single common
    # word is one token - not an identity, so its record hits are candidates only.
    return len(_name_tokens(seed)) >= 2


def _person_name_matches(seed: str, given: str, family: str) -> bool:
    """Ordered full-name match for a person record. 'Maria Garcia' must NOT match
    'Jose Maria Garcia-Garcia' just because both tokens appear somewhere: the seed's
    FIRST token must be the record's FIRST given name and the seed's LAST token must
    be in the family name. This is the human naming convention and it rejects the
    token-containment namesakes ORCID's fuzzy search returns."""
    stoks = _name_tokens(seed)
    if not stoks:
        return False
    gtoks = [t for t in re.split(r"[^a-z0-9]+", (given or "").lower()) if t]
    ftoks = [t for t in re.split(r"[^a-z0-9]+", (family or "").lower()) if t]
    alltoks = gtoks + ftoks
    if not all(t in alltoks for t in stoks):
        return False
    if len(stoks) == 1:
        return True
    if not gtoks or gtoks[0] != stoks[0]:
        return False
    if not ftoks or stoks[-1] not in ftoks:
        return False
    return True


async def wikidata(client: Client, seed: str) -> ModuleResult:
    url = "https://www.wikidata.org/w/api.php"
    try:
        data = await client.get_json(url, params={"action": "wbsearchentities", "search": seed,
                                                  "language": "en", "format": "json", "limit": 5})
    except Exception as exc:
        return ModuleResult(error="wikidata: " + describe(exc))
    out = []
    norm = lambda t: re.sub(r"[^a-z0-9]", "", str(t or "").lower())
    want = norm(seed)
    for hit in (data or {}).get("search") or []:
        label = str(hit.get("label") or "")
        desc = str(hit.get("description") or "")
        # wbsearchentities returns SEARCH HITS, not the person: a surname query
        # legitimately returns an asteroid (9793 Torvalds) and a Norwegian hill
        # (Torvaldsnakken). Only a label that equals the seed - or a description
        # that names a human - is a record about the subject; everything else is
        # a candidate match, reported low and labelled as such.
        label_hit = norm(label) == want and want
        is_person = bool(re.search(r"\b(human|person|writer|scientist|engineer|politician|"
                                   r"actor|athlete|businessman|businesswoman|author|journalist|"
                                   r"diplomat|officer|born)\b", desc, re.I))
        # A label match is NOT enough: "Torvalds" the family-name entity, the
        # asteroid 9793 Torvalds, a village, a genus - all have a label equal to
        # the seed. Only a description naming a HUMAN confirms a record about a person.
        not_person = bool(re.search(r"family name|surname|given name|disambiguation|asteroid|"
                                    r"genus|species|village|municipality|river|island|band|"
                                    r"album|film|novel|ship|crater|street|company|brand", desc, re.I))
        if is_person and not not_person and (label_hit or (want and norm(label)[:6] == want[:6])):
            out.append(Finding(kind="record", source="wikidata", title="Wikidata: " + label,
                               url="https://www.wikidata.org/wiki/" + str(hit.get("id")),
                               snippet=(desc or "")[:160], tier=1,
                               evidence="body_named",
                               data={"class": "wikidata", "id": hit.get("id"), "value": label}))
        else:
            out.append(Finding(kind="record", source="wikidata",
                               title="name match (unverified): Wikidata: " + label[:50],
                               url="https://www.wikidata.org/wiki/" + str(hit.get("id")),
                               snippet=(desc or "")[:160], tier=3,
                               evidence="handle_only", confidence=0.3,
                               data={"class": "wikidata", "id": hit.get("id"),
                                     "attribution": "search hit, not a label match"}))
    return ModuleResult(findings=out)


async def wikipedia(client: Client, seed: str) -> ModuleResult:
    """Wikipedia article lookup. en.wikipedia.org is the one records row verified to
    return the ACTUAL person for a real name and 0 hits for a fabricated one - the
    real-vs-fake control was run before wiring. Only an exact title match confirms;
    every other search hit is a candidate."""
    url = "https://en.wikipedia.org/w/api.php"
    try:
        data = await client.get_json(url, params={"action": "query", "list": "search",
                                                  "srsearch": seed, "format": "json",
                                                  "srlimit": 5})
    except Exception as exc:
        return ModuleResult(error="wikipedia: " + describe(exc))
    out = []
    norm = lambda t: re.sub(r"[^a-z0-9]", "", str(t or "").lower())
    want = norm(seed)
    for hit in ((data or {}).get("query") or {}).get("search") or []:
        title = str(hit.get("title") or "")
        snippet = re.sub(r"<[^>]+>", "", str(hit.get("snippet") or ""))[:200]
        if want and norm(title) == want and _name_specific(seed):
            out.append(Finding(kind="record", source="wikipedia",
                               title="Wikipedia: " + title,
                               url="https://en.wikipedia.org/wiki/" + title.replace(" ", "_"),
                               snippet=snippet, tier=1, evidence="body_named",
                               data={"class": "wikipedia", "value": title}))
        else:
            out.append(Finding(kind="record", source="wikipedia",
                               title="name match (unverified): Wikipedia: " + title[:50],
                               url="https://en.wikipedia.org/wiki/" + title.replace(" ", "_"),
                               snippet=snippet, tier=3, evidence="handle_only", confidence=0.3,
                               data={"class": "wikipedia",
                                     "attribution": "name match, not confirmed identity"}))
    return ModuleResult(findings=out)


_CORP_SUFFIX = re.compile(r"\b(limited|ltd|plc|llp|llc|inc|corp|corporation|company|group|"
                          r"holdings|enterprises|services|solutions|partnership|trust|"
                          r"foundation|association|management|capital|investments)\b", re.I)


async def sec_fulltext(client: Client, seed: str) -> ModuleResult:
    """SEC EDGAR full-text search. Control-verified: a real name returns filings,
    a fabricated name returns 0. A hit is a MENTION (a filing containing the token),
    not proof the filing is about the subject, so it is reported at handle_only with
    a snippet that says the token appears in a filing - never 'this is you'."""
    url = "https://efts.sec.gov/LATEST/search-index"
    try:
        data = await client.get_json(url, params={"q": '"' + seed + '"'})
    except Exception as exc:
        return ModuleResult(error="sec_fulltext: " + describe(exc))
    total = (((data or {}).get("hits") or {}).get("total") or {}).get("value") or 0
    if not total:
        return ModuleResult(findings=[])
    out = []
    for h in ((data or {}).get("hits") or {}).get("hits") or []:
        src = h.get("_source") or {}
        names = ", ".join(src.get("display_names") or [])[:120]
        fid = str(h.get("_id") or "")
        out.append(Finding(kind="exposure", source="sec_edgar",
                           title="SEC filing mentions this name: " + (fid.split(":")[-1] or fid)[:60],
                           url="https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany",
                           snippet=("filings containing the token (not proof it is the subject); "
                                    "entit(y/ies): " + names)[:200],
                           tier=3, evidence="handle_only", confidence=0.35,
                           data={"class": "sec_mention", "total_hits": total,
                                 "attribution": "token match in SEC filing"}))
    return ModuleResult(findings=out)


async def companies_house(client: Client, seed: str) -> ModuleResult:
    """UK Companies House officer search. Control-verified to discriminate: a real
    person's name returns officer appointment links, a fabricated name returns 0.
    An exact-name officer match is a genuine public record that a person by this
    name is a UK company director - but it can never confirm it is THE subject, so
    the snippet tells the operator to verify it is them."""
    url = "https://find-and-update.company-information.service.gov.uk/search/officers"
    try:
        html = await client.get_text(url, params={"q": seed})
    except Exception as exc:
        return ModuleResult(error="companies_house: " + describe(exc))
    norm = lambda t: re.sub(r"[^a-z0-9]", "", str(t or "").lower())
    want = norm(seed)
    out, seen = [], set()
    for href, txt in re.findall(r'<a[^>]+href="(/officers/[A-Za-z0-9_\-]+/appointments)"[^>]*>(.*?)</a>',
                                html or "", re.S):
        name = re.sub(r"<[^>]+>", "", txt).strip()
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        corporate = bool(_CORP_SUFFIX.search(name))
        if want and norm(name) == want and not corporate:
            out.append(Finding(kind="record", source="companies_house",
                               title="UK director (verify): " + name,
                               url="https://find-and-update.company-information.service.gov.uk" + href,
                               snippet="officer appointment(s) under this exact name — "
                                       "confirm it is the subject", tier=1, evidence="body_named",
                               data={"class": "directorship", "value": name}))
        else:
            out.append(Finding(kind="record", source="companies_house",
                               title="name match (unverified): UK officer " + name[:44],
                               url="https://find-and-update.company-information.service.gov.uk" + href,
                               snippet="officer name does not equal the seed or is a company",
                               tier=3, evidence="handle_only", confidence=0.3,
                               data={"class": "directorship",
                                     "attribution": "name does not equal seed"}))
    return ModuleResult(findings=out)


async def opensanctions(client: Client, seed: str) -> ModuleResult:
    url = "https://api.opensanctions.org/search/default"
    try:
        data = await client.get_json(url, params={"q": seed, "limit": 5})
    except Exception as exc:
        return ModuleResult(error="opensanctions: " + describe(exc))
    _tok = _name_tokens(seed)
    out = []
    for r in (data or {}).get("results") or []:
        names = ", ".join(((r.get("properties") or {}).get("name") or [])[:2])
        # A watchlist entity that merely shares the name is a namesake until every
        # seed token is present. Falsely naming a person as sanctioned is the worst
        # possible false positive, so an unconfirmed hit is a candidate only.
        exact = bool(_tok) and _name_specific(seed) and all(t in names.lower() for t in _tok)
        out.append(Finding(kind="record", source="opensanctions",
                           title=("watchlist: " if exact else "name match (unverified): watchlist: ")
                                 + str(r.get("caption") or names or "hit"),
                           url="https://www.opensanctions.org/entities/" + str(r.get("id")) + "/",
                           snippet="schema=" + str(r.get("schema")) + " names=" + names[:120]
                                   + ("" if exact else " - subject match NOT established"),
                           tier=1 if exact else 3,
                           evidence="body_named" if exact else "handle_only",
                           confidence=1.0 if exact else 0.35,
                           data={"class": "sanctions", "value": names,
                                 **({} if exact else {"attribution": "namesake-possible"})}))
    return ModuleResult(findings=out)


async def gleif(client: Client, seed: str) -> ModuleResult:
    url = "https://api.gleif.org/api/v1/lei-records"
    try:
        data = await client.get_json(url, params={"filter[fulltext]": seed, "page[size]": 3})
    except Exception as exc:
        return ModuleResult(error="gleif: " + describe(exc))
    _tok = _name_tokens(seed)
    _is_domain = bool(re.match(r"^[a-z0-9.\-]+\.[a-z]{2,}$", seed.lower().strip()))
    out = []
    for r in (data or {}).get("data") or []:
        entity = ((r.get("attributes") or {}).get("entity") or {})
        legal = (entity.get("legalName") or {}).get("name") or ""
        if _tok and not all(t in legal.lower() for t in _tok):
            continue
        lei = "https://api.gleif.org/api/v1/lei-records/" + str(r.get("id"))
        snip = "LEI=" + str(r.get("id")) + " legalName=" + str(legal)[:80]
        if _is_domain:
            # a company matching the operator's OWN domain is the operator's entity
            out.append(Finding(kind="record", source="gleif", title="legal entity: " + str(legal),
                               url=lei, snippet=snip, tier=3,
                               data={"class": "company", "value": legal}))
        else:
            # a company whose name merely contains a bare person-name is a namesake
            out.append(Finding(kind="record", source="gleif",
                               title="name match (unverified): legal entity: " + str(legal)[:40],
                               url=lei, snippet=snip + " - same person/company NOT established",
                               tier=3, evidence="handle_only", confidence=0.35,
                               data={"class": "company", "value": legal,
                                     "attribution": "namesake-possible"}))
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
    # Every significant seed token must be present. "asha" alone matches a
    # thousand academics; a fuzzy first-name hit is a NAMESAKE, never a record
    # about the subject. A single-token seed is not specific enough to confirm.
    out = []
    for r in (data.get("expanded-result") or [])[:10]:
        given = str(r.get("given-names") or "")
        family = str(r.get("family-names") or "")
        # Ordered match, not token containment: 'Maria Garcia' must not match
        # 'Jose Maria Garcia-Garcia'. A name is shared by many people, so a hit is
        # a candidate to verify, never a confirmed record about the subject.
        if not _person_name_matches(seed, given, family):
            continue
        name = (given + " " + family).strip()
        inst = ", ".join((r.get("institution-name") or [])[:2])
        out.append(Finding(kind="record", source="orcid",
                           title="name match (unverified): academic: " + name,
                           url="https://orcid.org/" + str(r.get("orcid-id")),
                           snippet="ORCID=" + str(r.get("orcid-id")) + " institution=" + inst[:80]
                                   + " - verify this is the same person",
                           tier=3, evidence="handle_only", confidence=0.35,
                           data={"class": "academic", "value": name,
                                 "attribution": "name match, identity not established"}))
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
    # CourtListener's v4 API answers 401 to anonymous callers on this network. A free
    # account token enables the arm; without one the honest answer is a gap that says
    # so, never "no cases".
    import os as _os
    _tok = _os.environ.get("COURTLISTENER_TOKEN", "").strip()
    _headers = {"Authorization": "Token " + _tok} if _tok else None
    try:
        resp = await client.get(url, params={"q": seed, "type": "o"}, headers=_headers, timeout=25.0)
    except Exception as exc:
        return ModuleResult(error="courtlistener: " + describe(exc))
    if resp.status_code in (401, 403):
        return ModuleResult(error="courtlistener: HTTP " + str(resp.status_code) +
                                  " - the API refused an anonymous query; set COURTLISTENER_TOKEN "
                                  "(free account) to enable this arm. Not a negative.")
    if resp.status_code != 200:
        return ModuleResult(error="courtlistener: status " + str(resp.status_code))
    try:
        data = resp.json()
    except Exception:
        return ModuleResult(error="courtlistener: non-JSON")
    # type=o searches opinion TEXT: a case whose judgement merely mentions the name
    # is not a case about the person. Party identity is not established by this query,
    # so every hit is a candidate, never a confirmed record.
    out = []
    for r in (data.get("results") or [])[:5]:
        out.append(Finding(kind="record", source="courtlistener",
                           title="name match (unverified): case: " + str(r.get("caseName"))[:100],
                           url="https://www.courtlistener.com" + str(r.get("absolute_url") or ""),
                           snippet="court=" + str(r.get("court")) + " filed=" + str(r.get("dateFiled"))
                                   + " - party identity not established",
                           tier=3, evidence="handle_only", confidence=0.35,
                           data={"class": "court", "attribution": "text mention, not a party"}))
    return ModuleResult(findings=out)
