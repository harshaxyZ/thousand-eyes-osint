"""Public record deep intelligence — government and official databases.

STRATEGY: We use only genuinely public, legally accessible record indexes.
No credential stuffing, no scraping private databases.

Sources:
  USA:
  1. PACER (federal court records) — requires login — SKIP

  2. CourtListener (keyless! — already in public_records_intel.py):
     Already covered

  3. FEC (campaign finance — already in public_records_intel.py):
     Already covered

  4. FOIA request logs:
     GET https://foia.state.gov/Search/Search.aspx

  5. USPS ZIP code lookup (keyless! — just validates city/state from ZIP):
     GET https://tools.usps.com/zip-code-lookup.htm?byaddress
     Not useful for person → ZIP, only ZIP → city

  6. Voter registration (varies by state, some public):
     Hard to standardize

  7. BVS (Business Verification Service):
     GET https://www.sos.ca.gov/business-programs/business-entities/
     GET https://businesssearch.sos.ca.gov/
     Requires form submission

  8. OpenCorporates (keyless! — already in name_intel.py):
     Already covered via officers search

  9. NPPES (National Provider Identifier — healthcare):
     GET https://npiregistry.cms.hhs.gov/api/?version=2.1&pretty=on&number={npi}
     GET https://npiregistry.cms.hhs.gov/api/?version=2.1&pretty=on&first_name={first}&last_name={last}&state={state}&limit=5
     Returns: provider name, address, specialty, NPI number!
     This is OPEN GOVERNMENT DATA — public health care provider registry

  10. USPTO patent database (keyless!):
       GET https://developer.uspto.gov/ibd-api/v1/application/applications?searchText=firstNamedApplicant:{name}&start=0&rows=5
       Returns: patent applications by name!

  11. Google Scholar API (keyless!):
       GET https://serpapi.com/search?engine=google_scholar_author&author_id={id}
       Requires API key but profile is public:
       GET https://scholar.google.com/citations?user={id}&hl=en
       Needs Google Scholar ID, not handle

  12. ORCID API (keyless! — already in orcid.py):
       Already covered

  13. NSF Award search (keyless!):
       GET https://api.nsf.gov/services/v1/awards.json?pdPIName={name}&printFields=piLastName,piFirstName,title,awardeeName
       Returns: NSF grants awarded to this person!

  14. NIH Reporter (keyless!):
       POST https://api.reporter.nih.gov/v2/projects/search
       body: {"criteria": {"pi_names": [{"first_name": "{first}", "last_name": "{last}"}]}, "limit": 5}
       Returns: NIH grants!

STRATEGY: NPI healthcare registry (name + address + specialty!), NSF grants (academic + researcher!), NIH Reporter
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def public_record_deep(client: Client, seed: str) -> ModuleResult:
    """Public record deep: NPI healthcare registry (name + address!), NSF/NIH grants (academic!)."""
    seed_clean = seed.strip()

    # For name seeds: split into first/last
    # For handle seeds: try as full name
    parts = seed_clean.split()
    if len(parts) < 2:
        return ModuleResult(skipped="public_record_deep: need full name (first last)")

    first_name = parts[0]
    last_name = parts[-1]

    findings: list[Finding] = []

    # 1. NPI healthcare registry (OPEN GOVERNMENT DATA!)
    try:
        npi_data = await client.get_json(
            "https://npiregistry.cms.hhs.gov/api/?version=2.1&first_name=" + first_name + "&last_name=" + last_name + "&limit=3&pretty=on",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(npi_data, dict) and npi_data.get("result_count", 0) > 0:
            results = npi_data.get("results") or []
            for provider in results[:2]:
                if not isinstance(provider, dict):
                    continue
                npi_number = provider.get("number") or ""
                basic = provider.get("basic") or {}
                p_first = basic.get("first_name") or ""
                p_last = basic.get("last_name") or ""
                p_credential = basic.get("credential") or ""
                p_gender = basic.get("gender") or ""
                p_enumeration_date = basic.get("enumeration_date") or ""

                taxonomies = provider.get("taxonomies") or []
                specialty = ""
                for tax in taxonomies[:1]:
                    if isinstance(tax, dict):
                        specialty = tax.get("desc") or ""

                addresses = provider.get("addresses") or []
                state = ""
                city = ""
                for addr in addresses[:1]:
                    if isinstance(addr, dict):
                        city = addr.get("city") or ""
                        state = addr.get("state") or ""

                full_name = p_first + " " + p_last
                if p_credential:
                    full_name += " " + p_credential

                findings.append(Finding(
                    kind="identity", source="public_record_deep",
                    title="NPI Registry: " + full_name
                          + (" — " + specialty[:30] if specialty else ""),
                    url="https://npiregistry.cms.hhs.gov/provider-view/" + npi_number,
                    snippet="NPI: name=" + full_name
                            + " npi=" + npi_number
                            + (" specialty=" + specialty[:25] if specialty else "")
                            + (" location=" + city + ", " + state if city else "")
                            + (" enrolled=" + p_enumeration_date[:7] if p_enumeration_date else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "value": full_name,
                          "npi": npi_number,
                          "specialty": specialty,
                          "location": city + (", " + state if state else "")},
                ))
    except Exception:
        pass

    # 2. NSF Award search (open government data — academic + researcher!)
    try:
        nsf_data = await client.get_json(
            "https://api.nsf.gov/services/v1/awards.json?pdPIName=" + first_name + "+" + last_name + "&printFields=piLastName,piFirstName,title,awardeeName,awardee,date&offset=1&rpp=3",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(nsf_data, dict) and nsf_data.get("response"):
            awards = nsf_data.get("response", {}).get("award") or []
            if isinstance(awards, list) and awards:
                for award in awards[:2]:
                    if not isinstance(award, dict):
                        continue
                    pi_first = award.get("piFirstName") or ""
                    pi_last = award.get("piLastName") or ""
                    award_title = award.get("title") or ""
                    institution = award.get("awardeeName") or ""
                    date = award.get("date") or ""

                    if pi_last:
                        findings.append(Finding(
                            kind="identity", source="public_record_deep",
                            title="NSF Grant: " + pi_first + " " + pi_last
                                  + (" at " + institution[:25] if institution else ""),
                            url="https://www.nsf.gov/awardsearch/simpleSearchResult?queryText=" + first_name + "+" + last_name,
                            snippet="NSF: pi=" + pi_first + " " + pi_last
                                    + (" institution=" + institution[:25] if institution else "")
                                    + (" award=" + award_title[:30] if award_title else "")
                                    + (" date=" + date[:7] if date else ""),
                            evidence="api_check", tier=1,
                            data={"class": "identity", "value": pi_first + " " + pi_last,
                                  "institution": institution,
                                  "platform": "nsf_grants"},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="public_record_deep: no public records for: " + seed_clean)
    return ModuleResult(findings=findings)
