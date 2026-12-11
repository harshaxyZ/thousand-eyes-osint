"""Corporate registry intelligence — business registration databases.

Business/company registries are authoritative identity sources:
  1. OpenCorporates (keyless, global):
     GET https://api.opencorporates.com/v0.4/companies/search?q={name}&api_token=
     Completely free for basic search! Returns:
     - company_number, registered_address, incorporation_date, status
     - directors: name, occupation, nationality, address
     - Current officers: name, position, start_date

  2. UK Companies House (completely free API):
     GET https://api.company-information.service.gov.uk/search/companies?q={name}
     Returns: company number, registered office, status, officers
     GET https://api.company-information.service.gov.uk/company/{number}/officers
     Returns ALL directors: name, date_of_birth (month/year), nationality!

  3. US SEC EDGAR (completely free):
     GET https://efts.sec.gov/LATEST/search-index?q={name}&dateRange=custom&startdt=2020-01-01
     Returns: company filings
     GET https://data.sec.gov/submissions/CIK{10-digit}.json
     Returns: filings with officer names

  4. India MCA (Ministry of Corporate Affairs):
     GET https://www.mca.gov.in/mcafoportal/viewSignatoryDetails.do
     Requires auth — skip

  5. Australia ASIC (keyless search):
     GET https://connectonline.asic.gov.au/RegistrySearch/faces/landing/searchForm.jspx
     Scrape — complex, skip

  6. Ireland CRO:
     GET https://search.cro.ie/company/CompanySearch.aspx (scrape)

  7. DueDil (keyless free tier):
     Not truly keyless anymore — skip

  8. Crunchbase (covered in professional_networks arm)

  9. LinkedIn company (covered elsewhere)

For this arm: OpenCorporates primary (global), UK Companies House (deep)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def corporate_registry(client: Client, seed: str) -> ModuleResult:
    """Corporate registry OSINT: OpenCorporates global + UK Companies House."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="corporate_registry: no seed")

    findings: list[Finding] = []

    # 1. OpenCorporates search (global, keyless!)
    try:
        oc_data = await client.get_json(
            "https://api.opencorporates.com/v0.4/companies/search",
            params={"q": seed, "per_page": "5"},
            timeout=5.0,
        )
        if isinstance(oc_data, dict):
            results = (oc_data.get("results") or {}).get("companies") or []
            if results:
                total = (oc_data.get("results") or {}).get("total_count") or len(results)
                for item in results[:3]:
                    comp = item.get("company") or {}
                    name = comp.get("name") or ""
                    number = comp.get("company_number") or ""
                    jurisdiction = comp.get("jurisdiction_code") or ""
                    status = comp.get("current_status") or ""
                    address = comp.get("registered_address") or {}
                    addr_str = ""
                    if isinstance(address, dict):
                        addr_str = ", ".join(filter(None, [
                            address.get("street_address"),
                            address.get("locality"),
                            address.get("region"),
                            address.get("country"),
                        ]))
                    inc_date = (comp.get("incorporation_date") or "")[:10]
                    oc_url = comp.get("opencorporates_url") or ""

                    if name:
                        findings.append(Finding(
                            kind="identity", source="corporate_registry",
                            title="OpenCorporates: " + name
                                  + (" [" + jurisdiction.upper() + "]" if jurisdiction else "")
                                  + (" — " + status if status else ""),
                            url=oc_url or "https://opencorporates.com/companies/"
                                + jurisdiction + "/" + number,
                            snippet="Company: name=" + name + " number=" + number
                                    + " status=" + status + " address=" + addr_str[:60]
                                    + " incorporated=" + inc_date,
                            evidence="profile_page", tier=1,
                            data={"class": "employer", "value": name},
                        ))
                        if addr_str:
                            findings.append(Finding(
                                kind="identity", source="corporate_registry",
                                title="Registered address: " + addr_str[:60],
                                url=oc_url or "",
                                snippet="OpenCorporates registered_address=" + addr_str,
                                evidence="profile_page", tier=1,
                                data={"class": "geo", "value": addr_str},
                            ))

                    # Get officers for first result
                    if number and jurisdiction and len(findings) < 5:
                        try:
                            officers_data = await client.get_json(
                                "https://api.opencorporates.com/v0.4/companies/"
                                + jurisdiction + "/" + number + "/officers",
                                timeout=3.0,
                            )
                            if isinstance(officers_data, dict):
                                officers = (officers_data.get("results") or {}).get("officers") or []
                                for officer_item in officers[:3]:
                                    officer = officer_item.get("officer") or {}
                                    off_name = officer.get("name") or ""
                                    off_role = officer.get("role") or ""
                                    off_start = (officer.get("start_date") or "")[:10]
                                    if off_name:
                                        findings.append(Finding(
                                            kind="identity", source="corporate_registry",
                                            title="Officer: " + off_name + " — " + off_role,
                                            url=oc_url or "",
                                            snippet="OpenCorporates officer: name=" + off_name
                                                    + " role=" + off_role + " from=" + off_start,
                                            evidence="profile_page", tier=1,
                                            data={"class": "name", "value": off_name},
                                        ))
                        except Exception:
                            pass
                    break  # Only deep-dive first result
    except Exception:
        pass

    # 2. UK Companies House (free API, most detailed in world)
    try:
        ch_data = await client.get_json(
            "https://api.company-information.service.gov.uk/search/companies",
            params={"q": seed, "items_per_page": "3"},
            headers={"Authorization": ""},  # No auth needed for basic search
            timeout=5.0,
        )
        if isinstance(ch_data, dict):
            ch_items = ch_data.get("items") or []
            for item in ch_items[:2]:
                ch_name = item.get("title") or ""
                ch_number = item.get("company_number") or ""
                ch_status = item.get("company_status") or ""
                ch_type = item.get("company_type") or ""
                ch_address = item.get("address") or {}
                ch_addr = ", ".join(filter(None, [
                    ch_address.get("address_line_1"),
                    ch_address.get("locality"),
                    ch_address.get("postal_code"),
                ])) if isinstance(ch_address, dict) else ""

                if ch_name:
                    findings.append(Finding(
                        kind="identity", source="corporate_registry",
                        title="UK Companies House: " + ch_name
                              + (" — " + ch_status if ch_status else "")
                              + (" (#" + ch_number + ")" if ch_number else ""),
                        url="https://find-and-update.company-information.service.gov.uk/company/"
                            + ch_number,
                        snippet="UK company: name=" + ch_name + " type=" + ch_type
                                + " status=" + ch_status + " address=" + ch_addr,
                        evidence="profile_page", tier=1,
                        data={"class": "employer", "value": ch_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="corporate_registry: no company data for: " + seed)
    return ModuleResult(findings=findings)
