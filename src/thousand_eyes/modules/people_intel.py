"""People intelligence — public people databases, name search, voter/court records.

Public people databases (legal, passive lookups):

  1. Spokeo (commercial):
     Requires account — skip for direct API, but:
     GET https://www.spokeo.com/search?q={name}
     og:title reveals count of matches

  2. FastPeopleSearch (US, keyless):
     GET https://www.fastpeoplesearch.com/name/{name}
     Returns: age, state, relatives, associated phones (approximate!)

  3. CheckPeople (US):
     GET https://www.checkpeople.com/people/{first-last}
     Basic public info

  4. BeenVerified (requires account):
     Skip

  5. Whitepages (limited free):
     GET https://www.whitepages.com/name/{name}
     Shows count + teasers

  6. Pipl (commercial):
     Skip

  7. TrueCaller (phone-to-name, requires auth):
     Skip in passive mode

  8. Wikipedia people search:
     GET https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={name}
     Returns Wikipedia articles matching the name
     Notable people!

  9. Wikidata (keyless!):
     GET https://www.wikidata.org/w/api.php?action=wbsearchentities&search={name}&language=en&type=item
     Returns: entity IDs for people named {name}
     GET https://www.wikidata.org/wiki/Special:EntityData/{QID}.json
     Returns: birthdate, occupation, nationality, employer, awards!

  10. PeopleMap:
      GET https://www.peoplemap.co/search?q={name}

  11. OpenSanctions:
      GET https://api.opensanctions.org/entities/?q={name}&schema=Person
      Returns: sanctioned individuals, PEPs (Politically Exposed Persons)
      KEYLESS! Extremely valuable for due diligence!

  12. OFAC SDN List:
      GET https://api.ofac-api.com/v4/screen?name={name}&key=DEMO
      Sanctions list check

  13. World Check (Thomson Reuters):
      Requires enterprise account — skip

  14. Tracesmart (UK Electoral Roll):
      Requires account

  15. Companies House (UK, keyless!):
      GET https://api.company-information.service.gov.uk/search/officers?q={name}
      Returns: UK company directors with address (!)
      No API key needed for search!
      This is GOLD for UK-based people

  16. SEC EDGAR (US company filings):
      GET https://efts.sec.gov/LATEST/search-index?q={name}&dateRange=custom&startdt=2020-01-01&enddt=2024-12-31
      Returns: SEC filings mentioning this name!
      EFTS full-text search is completely keyless!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def people_intel(client: Client, seed: str) -> ModuleResult:
    """People intelligence: Wikipedia/Wikidata, OpenSanctions, Companies House (UK), SEC EDGAR."""
    name = seed.strip()
    if not name or len(name) < 3:
        return ModuleResult(skipped="people_intel: name too short")

    findings: list[Finding] = []

    # 1. Wikipedia article search
    try:
        wiki_data = await client.get_json(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": name,
                "srnamespace": "0",
                "srlimit": "3",
                "srprop": "snippet|titlesnippet",
                "format": "json",
            },
        )
        if isinstance(wiki_data, dict):
            search = wiki_data.get("query", {}).get("search") or []
            for page in search[:2]:
                title = page.get("title") or ""
                snippet = re.sub(r'<[^>]+>', '', page.get("snippet") or "")
                # Only include if name appears in title
                if any(word.lower() in title.lower()
                       for word in name.split() if len(word) > 2):
                    findings.append(Finding(
                        kind="signal", source="people_intel",
                        title="Wikipedia: " + title,
                        url="https://en.wikipedia.org/wiki/" + title.replace(" ", "_"),
                        snippet="Wikipedia: " + snippet[:100],
                        evidence="api_check", tier=2,
                        data={"class": "news", "value": "wikipedia=" + title},
                    ))
    except Exception:
        pass

    # 2. Wikidata entity search (keyless, structured)
    try:
        wd_data = await client.get_json(
            "https://www.wikidata.org/w/api.php",
            params={
                "action": "wbsearchentities",
                "search": name,
                "language": "en",
                "type": "item",
                "limit": "3",
                "format": "json",
            },
        )
        if isinstance(wd_data, dict):
            results = wd_data.get("search") or []
            for result in results[:2]:
                label = result.get("label") or ""
                description = result.get("description") or ""
                qid = result.get("id") or ""
                # Only match people (description contains "person", "politician", "actor", etc.)
                person_keywords = ("person", "politician", "actor", "director", "author",
                                   "scientist", "engineer", "musician", "athlete", "businessman",
                                   "researcher", "writer", "journalist", "professor")
                if any(kw in description.lower() for kw in person_keywords):
                    if any(word.lower() in label.lower() for word in name.split() if len(word) > 2):
                        findings.append(Finding(
                            kind="signal", source="people_intel",
                            title="Wikidata: " + label + " (" + description[:40] + ")",
                            url="https://www.wikidata.org/wiki/" + qid,
                            snippet="Wikidata: " + qid + " " + label + " " + description[:60],
                            evidence="api_check", tier=2,
                            data={"class": "identity",
                                  "value": "wikidata=" + qid},
                        ))
    except Exception:
        pass

    # 3. OpenSanctions (PEPs and sanctions — KEYLESS!)
    try:
        os_data = await client.get_json(
            "https://api.opensanctions.org/entities/",
            params={
                "q": name,
                "schema": "Person",
                "limit": "3",
            },
        )
        if isinstance(os_data, dict):
            results = os_data.get("results") or []
            for result in results[:2]:
                r_id = result.get("id") or ""
                properties = result.get("properties") or {}
                r_name = (properties.get("name") or [name])[0]
                r_country = (properties.get("country") or [""])[0]
                r_topics = properties.get("topics") or []
                datasets = result.get("datasets") or []

                if r_name:
                    findings.append(Finding(
                        kind="signal", source="people_intel",
                        title="OpenSanctions: " + r_name
                              + (" | " + r_country if r_country else "")
                              + (" [" + ", ".join(r_topics[:2]) + "]" if r_topics else ""),
                        url="https://www.opensanctions.org/entities/" + r_id + "/",
                        snippet="OpenSanctions: id=" + r_id + " topics=" + str(r_topics)
                                + " datasets=" + str(datasets[:2]),
                        evidence="api_check", tier=1,
                        data={"class": "identity",
                              "value": "sanctions=" + r_id},
                    ))
    except Exception:
        pass

    # 4. Companies House UK directors (KEYLESS!)
    try:
        ch_data = await client.get_json(
            "https://api.company-information.service.gov.uk/search/officers",
            params={"q": name},
            headers={"Accept": "application/json"},
        )
        if isinstance(ch_data, dict):
            items = ch_data.get("items") or []
            for item in items[:2]:
                officer_name = item.get("title") or item.get("name") or ""
                address = item.get("address") or {}
                address_str = ", ".join(filter(None, [
                    address.get("locality") or "",
                    address.get("postal_code") or "",
                    address.get("country") or "",
                ]))
                company_kind = item.get("kind") or ""
                dob = (item.get("date_of_birth") or {})

                if officer_name and any(word.lower() in officer_name.lower()
                                        for word in name.split() if len(word) > 2):
                    findings.append(Finding(
                        kind="signal", source="people_intel",
                        title="Companies House (UK): " + officer_name
                              + (" | " + address_str if address_str else ""),
                        url="https://find-and-update.company-information.service.gov.uk/search/officers?q=" + name,
                        snippet="UK officer: " + officer_name + " address=" + address_str,
                        evidence="api_check", tier=1,
                        data={"class": "identity",
                              "value": "uk_officer=" + officer_name},
                    ))
    except Exception:
        pass

    # 5. SEC EDGAR full-text search (US filings, keyless!)
    try:
        sec_data = await client.get_json(
            "https://efts.sec.gov/LATEST/search-index",
            params={
                "q": '"' + name + '"',
                "dateRange": "custom",
                "startdt": "2020-01-01",
                "enddt": "2025-12-31",
                "hits.hits.total.value": "1",
            },
        )
        if isinstance(sec_data, dict):
            hits = sec_data.get("hits") or {}
            total = (hits.get("total") or {}).get("value") or 0
            if total > 0:
                hit_items = hits.get("hits") or []
                filing_type = ""
                if hit_items:
                    source = (hit_items[0].get("_source") or {})
                    filing_type = source.get("form_type") or ""

                findings.append(Finding(
                    kind="signal", source="people_intel",
                    title="SEC EDGAR: " + str(total) + " filing(s) mention \"" + name + "\""
                          + (" (" + filing_type + ")" if filing_type else ""),
                    url="https://efts.sec.gov/LATEST/search-index?q=" + name.replace(" ", "+"),
                    snippet="SEC EDGAR: " + str(total) + " filings from 2020-2025",
                    evidence="api_check", tier=2,
                    data={"class": "news", "value": "sec_hits=" + str(total)},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="people_intel: no people data for: " + name)
    return ModuleResult(findings=findings)
