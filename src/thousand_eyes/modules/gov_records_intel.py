"""Government records and public data intelligence.

Government agencies publish public data that can pivot to real identity.

Sources:
  1. PACER (federal court records — requires auth) — SKIP

  2. EDGAR (SEC filings — keyless!):
     GET https://efts.sec.gov/LATEST/search-index?q={handle}&dateRange=custom&startdt=2000-01-01&enddt=2026-12-31&forms=DEF+14A
     GET https://efts.sec.gov/LATEST/search-index?q="{handle}"&forms=&hits.hits.total.value=5
     Shows: corporate officers, beneficial owners

     EDGAR full-text search API (keyless!):
     GET https://efts.sec.gov/LATEST/search-index?q={handle}&forms=&hits.hits.total.value=5
     Returns: filings mentioning the person

  3. FOIA requests (MuckRock — already in legal_intel.py) — SKIP

  4. FEC (Federal Election Commission — keyless!):
     Campaign finance disclosures
     GET https://api.open.fec.gov/v1/candidates/?q={handle}&api_key=DEMO_KEY&per_page=5
     Returns: { results: [{ name, state, office, party, ... }] }
     Real name + political affiliation + state!

  5. OpenSecrets (keyless!):
     Lobbying and campaign finance

  6. Lobbyist disclosures (various states)

  7. Patent search (USPTO — keyless!):
     GET https://developer.uspto.gov/ibd-api/v1/application/grants?patentNumber=&patentApplicationNumber=&assigneeEntityName=&firstNamedInventor={handle}&limit=5
     But: JSON API needs date range

     USPTO PatentsView API (keyless!):
     GET https://search.patentsview.org/api/v1/patent/?q={"_or":[{"_contains":{"inventor_first_name":"{first}"}},{"_contains":{"inventor_last_name":"{last}"}}]}&f=["patent_id","patent_title","inventor_first_name","inventor_last_name"]&o={"per_page":5}
     Requires JSON query

  8. FCC licenses (keyless!):
     GET https://data.fcc.gov/api/license-view/basicSearch/getLicenses?searchValue={handle}&format=json&limit=5
     Returns: licenses, callsigns, addresses
     Real name + address!

  9. FAA pilot certificates (keyless!):
     GET https://amsrvs.registry.faa.gov/airmeninquiry/Main.aspx
     GET https://registry.faa.gov/aircraftinquiry/NNumber_Results.aspx?nNumberTxt={tail}

  10. WHOIS (domain registration — already in domain_intel arms) — SKIP

  11. PropertyShark (requires auth) — SKIP

  12. Voter registration (requires auth or state-specific) — SKIP

  13. FEC API: candidate and contributor search (keyless!)

  14. OpenCorporates (already in legal_intel.py) — SKIP

STRATEGY: FEC API (keyless! political candidate/donor!), FCC licenses (keyless! name + address!),
          EDGAR full-text search (corporate officer name matching!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def gov_records_intel(client: Client, seed: str) -> ModuleResult:
    """Gov records intel: FEC API (political candidate!), FCC licenses, EDGAR filings."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gov_records_intel: no handle")

    findings: list[Finding] = []

    # 1. FEC campaign finance API (keyless! — real name + political affiliation!)
    try:
        fec_data: Any = await client.get_json(
            "https://api.open.fec.gov/v1/candidates/",
            params={"q": handle, "api_key": "DEMO_KEY", "per_page": "5"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(fec_data, dict) and fec_data.get("results"):
            for candidate in (fec_data.get("results") or [])[:2]:
                fec_name = candidate.get("name") or ""
                fec_state = candidate.get("state") or ""
                fec_office = candidate.get("office_full") or ""
                fec_party = candidate.get("party_full") or ""
                fec_id = candidate.get("candidate_id") or ""

                if fec_name and handle.lower() in fec_name.lower().replace(" ", "").replace(",", ""):
                    findings.append(Finding(
                        kind="identity", source="gov_records_intel",
                        title="FEC: " + fec_name + " [" + fec_party + " candidate, " + fec_state + "]",
                        url="https://www.fec.gov/data/candidate/" + fec_id if fec_id else "https://www.fec.gov",
                        snippet="FEC: name=" + fec_name
                                + " state=" + fec_state
                                + " office=" + fec_office
                                + " party=" + fec_party,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "fec",
                              "value": handle,
                              "real_name": fec_name,
                              "state": fec_state,
                              "party": fec_party},
                    ))
                    break
    except Exception:
        pass

    # 2. FCC license search (keyless! — name + address!)
    try:
        fcc_data: Any = await client.get_json(
            "https://data.fcc.gov/api/license-view/basicSearch/getLicenses",
            params={"searchValue": handle, "format": "json", "limit": "5"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(fcc_data, dict):
            licenses = (fcc_data.get("Licenses") or {}).get("License") or []
            if isinstance(licenses, dict):
                licenses = [licenses]
            for lic in (licenses or [])[:2]:
                lic_name = lic.get("licName") or ""
                lic_call = lic.get("callsign") or ""
                lic_service = lic.get("serviceDesc") or ""
                lic_city = lic.get("licCity") or ""
                lic_state = lic.get("licState") or ""

                if lic_name and handle.lower() in lic_name.lower().replace(" ", "").replace(",", ""):
                    findings.append(Finding(
                        kind="identity", source="gov_records_intel",
                        title="FCC: " + lic_name
                              + (" [" + lic_call + "]" if lic_call else "")
                              + (" " + lic_city + ", " + lic_state if lic_city else ""),
                        url="https://wireless.fcc.gov/UlsApp/UlsSearch/searchLicense.jsp",
                        snippet="FCC license: name=" + lic_name
                                + (" callsign=" + lic_call if lic_call else "")
                                + (" service=" + lic_service if lic_service else "")
                                + (" location=" + lic_city + ", " + lic_state if lic_city else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "fcc",
                              "value": handle,
                              "real_name": lic_name,
                              "callsign": lic_call,
                              "city": lic_city,
                              "state": lic_state},
                    ))
                    break
    except Exception:
        pass

    # 3. EDGAR full-text search (corporate officer mentions!)
    try:
        ed_data: Any = await client.get_json(
            "https://efts.sec.gov/LATEST/search-index",
            params={"q": '"' + handle + '"', "forms": "DEF 14A", "dateRange": "custom",
                    "startdt": "2015-01-01", "enddt": "2026-12-31"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(ed_data, dict) and ed_data.get("hits"):
            hits_total = (ed_data.get("hits") or {}).get("total") or {}
            total = hits_total.get("value") or 0 if isinstance(hits_total, dict) else 0

            if total and total > 0:
                first_hit = ((ed_data.get("hits") or {}).get("hits") or [{}])[0]
                ed_company = (first_hit.get("_source") or {}).get("display_names") or []
                ed_company_name = ed_company[0] if ed_company else ""
                ed_form = (first_hit.get("_source") or {}).get("form_type") or ""

                findings.append(Finding(
                    kind="identity", source="gov_records_intel",
                    title="SEC EDGAR: " + handle + " → " + str(total) + " corporate filing mentions",
                    url="https://efts.sec.gov/LATEST/search-index?q=" + handle,
                    snippet="EDGAR: filings=" + str(total)
                            + (" company=" + ed_company_name if ed_company_name else "")
                            + (" form=" + ed_form if ed_form else ""),
                    evidence="api_check", tier=2,
                    data={"class": "identity", "platform": "edgar",
                          "value": handle,
                          "filing_count": total,
                          "company": ed_company_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gov_records_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
