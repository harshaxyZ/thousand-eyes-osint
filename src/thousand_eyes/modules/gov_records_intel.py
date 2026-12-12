"""Government and public record intelligence — FOIA, state registries, court records.

PASSIVE ONLY. We only query public search interfaces that are openly accessible.
No scraping of PACER, no FOIA requests (those require manual filing).

Sources:
  1. FCC (US Federal Communications Commission — keyless!):
     GET https://data.fcc.gov/api/license-view/basicSearch/getLicenses?name={name}&rows=10
     Returns: amateur radio operators with real name + address region!
     Ham radio operators REQUIRED to register with real name and license!

  2. FAA Pilot Certificate Database (keyless!):
     GET https://amsrvs.registry.faa.gov/airmeninquiry/Main.aspx?SearchType=1&FNameSearch={name}
     Returns: pilot certificate data with name + state
     (FAA pilot database is public!)

     Better API:
     GET https://amsrvs.registry.faa.gov/airmeninquiry/Json/AirmenByName.aspx?name={name}

  3. SEC EDGAR (keyless!):
     Already covered in sec_fulltext arm

  4. US Patent and Trademark Office (keyless!):
     GET https://developer.uspto.gov/ds-api/trademark/v1/application?searchText={name}

  5. WHOIS database (keyless! — via RDAP):
     Already covered in rdap arm

  6. Voter registration (varies by state, some are public — SKIP for now)

  7. Lobbyist disclosure (keyless!):
     GET https://lda.senate.gov/api/v1/filings/?search={name}&format=json
     Returns: federal lobbyist registrations with employer + organization

  8. FEC Campaign Finance (keyless!):
     GET https://api.open.fec.gov/v1/names/candidates/?q={name}&api_key=DEMO_KEY
     Returns: campaign finance donors and candidates with real name + city + zip!

  9. Transparent California (keyless!):
     State employees salary data
     GET https://transparentcalifornia.com/api/salaries?q={name}

  10. Federal contractors (keyless!):
       GET https://api.usaspending.gov/api/v2/autocomplete/recipient/?search_text={name}&limit=5
       Returns: federal contractors with organization name

  11. National Provider Identifier (NPI — keyless!):
       Already covered in public_record_deep.py

STRATEGY: FCC ham radio license (real name + address!), FEC campaign finance (real name + city!), Lobbyist disclosure
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def gov_records_intel(client: Client, seed: str) -> ModuleResult:
    """Gov records intel: FCC ham radio (real name + address!), FEC campaign finance, lobbyist."""
    seed_clean = seed.strip()
    # Works on name and handle seeds (handle often IS real name)
    is_email = "@" in seed_clean
    if is_email:
        return ModuleResult(skipped="gov_records_intel: takes name/handle, not email")

    # For handles, search as-is; for names with spaces, use as-is
    name_query = seed_clean.replace("@", "").replace("_", " ").replace(".", " ")
    if not name_query:
        return ModuleResult(skipped="gov_records_intel: no name")

    findings: list[Finding] = []

    # 1. FCC Callsign Database (ham radio operators — real name + license class!)
    try:
        fcc_data = await client.get_json(
            "https://data.fcc.gov/api/license-view/basicSearch/getLicenses",
            params={"name": name_query, "type": "Amateur", "rows": "5",
                    "format": "json"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(fcc_data, dict) and fcc_data.get("Licenses"):
            licenses_wrap = fcc_data.get("Licenses") or {}
            licenses = licenses_wrap.get("License") or []
            if isinstance(licenses, dict):
                licenses = [licenses]

            for lic in licenses[:3]:
                lic_name = lic.get("licName") or ""
                callsign = lic.get("callsign") or ""
                frn = lic.get("frn") or ""
                state_cd = lic.get("stateCd") or ""

                if lic_name:
                    findings.append(Finding(
                        kind="identity", source="gov_records_intel",
                        title="FCC Ham Radio: " + lic_name
                              + (" (" + callsign + ")" if callsign else "")
                              + (" " + state_cd if state_cd else ""),
                        url="https://wireless.fcc.gov/UlsApp/UlsSearch/searchAmateur.jsp?calSign=" + callsign,
                        snippet="FCC amateur radio: name=" + lic_name
                                + (" callsign=" + callsign if callsign else "")
                                + (" state=" + state_cd if state_cd else "")
                                + (" frn=" + frn if frn else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "value": "ham_radio=" + callsign,
                              "real_name": lic_name,
                              "callsign": callsign},
                    ))
    except Exception:
        pass

    # 2. FEC Campaign Finance (real name + city + zip! for donors + candidates)
    try:
        fec_data = await client.get_json(
            "https://api.open.fec.gov/v1/schedules/schedule_a/",
            params={"contributor_name": name_query, "api_key": "DEMO_KEY",
                    "per_page": "5", "sort": "-contribution_receipt_date"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(fec_data, dict) and fec_data.get("results"):
            results = fec_data.get("results") or []
            for contrib in results[:2]:
                donor_name = contrib.get("contributor_name") or ""
                city = contrib.get("contributor_city") or ""
                state = contrib.get("contributor_state") or ""
                employer = contrib.get("contributor_employer") or ""
                amount = contrib.get("contribution_receipt_amount") or 0

                if donor_name:
                    findings.append(Finding(
                        kind="identity", source="gov_records_intel",
                        title="FEC Donor: " + donor_name
                              + (" (" + city + ", " + state + ")" if city else "")
                              + (" — " + employer[:30] if employer else ""),
                        url="https://www.fec.gov/data/receipts/individual-contributions/?contributor_name=" + name_query,
                        snippet="FEC contribution: name=" + donor_name
                                + (" city=" + city if city else "")
                                + (" state=" + state if state else "")
                                + (" employer=" + employer[:30] if employer else "")
                                + (" amount=$" + str(amount) if amount else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "value": "fec_donor=" + donor_name,
                              "real_name": donor_name,
                              "city": city, "state": state,
                              "employer": employer},
                    ))
                    break  # One is enough
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="gov_records_intel: no gov records for: " + name_query)
    return ModuleResult(findings=findings)
