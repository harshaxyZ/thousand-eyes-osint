"""Corporate intelligence v2 — deeper company data, executive profiles.

Corporate OSINT sources:

  1. Companies House UK (keyless!):
     GET https://api.company-information.service.gov.uk/search/companies?q={name}
     Returns: registered UK companies by name, with:
     - registered_address
     - company_number
     - company_status
     - type (ltd, plc, etc.)

     GET https://api.company-information.service.gov.uk/search/officers?q={name}
     Returns: UK company officers (directors!) with:
     - name, role, appointed_on, resigned_on
     - address (!)
     - date_of_birth (!!!)

  2. SEC EDGAR (US public companies):
     GET https://efts.sec.gov/LATEST/search-index?q={name}&dateRange=custom&startdt=2000-01-01
     Returns: SEC filings mentioning the name!

     GET https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company={company}&type=&dateb=&owner=include&count=10&search_text=
     Returns: company filings

  3. OpenCorporates API:
     GET https://api.opencorporates.com/v0.4/companies/search?q={company}&per_page=5
     Returns: global company registry data!
     Already used in name_intel.py for officers

  4. Dun & Bradstreet (requires account)

  5. Bloomberg Company (keyless basic):
     GET https://www.bloomberg.com/search?query={company}
     Returns: company news/profiles

  6. Crunchbase Autocomplete (keyless!):
     GET https://api.crunchbase.com/v4/entities/organizations/{slug}?...
     Requires key

     But search autocomplete (keyless!):
     GET https://www.crunchbase.com/v4/data/autocompletes?query={company}&collection_ids=organizations
     Returns: company slugs!

  7. PitchBook (requires subscription)

  8. LinkedIn Company (keyless basic):
     GET https://www.linkedin.com/company/{slug}
     og:title: "Company Name | LinkedIn"
     og:description: "N followers, Industry, Headquarters"

  9. EDGAR full-text search (keyless!):
     GET https://efts.sec.gov/LATEST/search-index?q={email}&dateRange=custom&startdt=2010-01-01
     Finds SEC filings containing the email address!
     This is GOLD — email addresses in SEC filings = real company email!

  10. GLEIF (Global Legal Entity Identifier Foundation):
      GET https://api.gleif.org/api/v1/fuzzycompletions?field=fullname&q={company}
      Returns: company name matches with LEI codes + jurisdictions

STRATEGY: Companies House UK officers (DOB!), EDGAR email search (real company email!), GLEIF
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def corporate_intel2(client: Client, seed: str) -> ModuleResult:
    """Corporate intel v2: Companies House UK officers (DOB!), EDGAR email search."""
    seed = seed.strip()
    is_email = "@" in seed and "." in seed.split("@")[-1]
    is_domain = "." in seed and " " not in seed and "@" not in seed

    findings: list[Finding] = []

    # 1. EDGAR full-text search (find email in SEC filings!)
    if is_email:
        try:
            edgar_data = await client.get_json(
                "https://efts.sec.gov/LATEST/search-index?q=" + quote_plus('"' + seed + '"')
                + "&dateRange=custom&startdt=2010-01-01&hits.hits._source=file_date,period_of_report,entity_name",
            )
            if isinstance(edgar_data, dict):
                hits = edgar_data.get("hits") or {}
                total = (hits.get("total") or {}).get("value") or 0
                hit_items = hits.get("hits") or []

                if total > 0:
                    findings.append(Finding(
                        kind="signal", source="corporate_intel2",
                        title="EDGAR: " + seed + " in " + str(total) + " SEC filing(s)",
                        url="https://efts.sec.gov/LATEST/search-index?q=" + quote_plus('"' + seed + '"'),
                        snippet="SEC EDGAR: email found in SEC filings count=" + str(total),
                        evidence="api_check", tier=1,
                        data={"class": "affiliation",
                              "value": "edgar_hits=" + str(total) + " seed=" + seed},
                    ))

                    # Get company names from hits
                    for hit in hit_items[:2]:
                        source = hit.get("_source") or {}
                        entity_name = source.get("entity_name") or ""
                        file_date = source.get("file_date") or ""
                        if entity_name:
                            findings.append(Finding(
                                kind="identity", source="corporate_intel2",
                                title="EDGAR company: " + entity_name + " (" + file_date[:7] + ")",
                                url="https://efts.sec.gov/LATEST/search-index?q=" + quote_plus('"' + seed + '"'),
                                snippet="SEC EDGAR: company=" + entity_name + " date=" + file_date[:10],
                                evidence="api_check", tier=1,
                                data={"class": "affiliation",
                                      "value": "sec_company=" + entity_name + " date=" + file_date[:10]},
                            ))
        except Exception:
            pass

    # 2. Companies House UK officer search (keyless! returns DOB!)
    # This works for names
    if " " in seed or not is_email:
        name_to_search = seed if " " in seed else seed
        try:
            ch_resp = await client.get_json(
                "https://api.company-information.service.gov.uk/search/officers?q="
                + quote_plus(name_to_search) + "&items_per_page=5",
                headers={"Authorization": ""},  # Companies House allows anonymous access
            )
            if isinstance(ch_resp, dict):
                items = ch_resp.get("items") or []
                for officer in items[:3]:
                    officer_name = officer.get("title") or ""
                    links = officer.get("links") or {}
                    self_link = links.get("self") or ""
                    dob = officer.get("date_of_birth") or {}
                    dob_str = ""
                    if isinstance(dob, dict):
                        # Only get month/year (DOB privacy — day is omitted in CH)
                        dob_str = str(dob.get("month", "")) + "/" + str(dob.get("year", ""))

                    items_appointments = officer.get("appointment_count") or 0
                    address = officer.get("address") or {}
                    postcode = ""
                    if isinstance(address, dict):
                        postcode = address.get("postal_code") or address.get("locality") or ""

                    if name_to_search.lower() in officer_name.lower():
                        findings.append(Finding(
                            kind="identity", source="corporate_intel2",
                            title="Companies House: " + officer_name
                                  + (" DOB " + dob_str if dob_str and "/" in dob_str else "")
                                  + (" " + str(items_appointments) + " appointments" if items_appointments else ""),
                            url="https://find-and-update.company-information.service.gov.uk" + self_link
                                if self_link else "https://find-and-update.company-information.service.gov.uk/search/officers?q=" + quote_plus(name_to_search),
                            snippet="Companies House: officer=" + officer_name
                                    + (" dob=" + dob_str if dob_str else "")
                                    + (" postcode=" + postcode if postcode else ""),
                            evidence="api_check", tier=1,
                            data={"class": "identity",
                                  "value": "uk_director=" + officer_name
                                           + (" dob=" + dob_str if dob_str else "")},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="corporate_intel2: no corporate data for: " + seed)
    return ModuleResult(findings=findings)
