"""Legal and court record intelligence.

Public court records are a goldmine for OSINT — real names, addresses,
legal filings, business registrations.

SECURITY CONSTRAINTS:
- Passive lookups only: public records databases
- Never probe login systems, never submit forms with fake credentials
- Report what records say; acknowledge uncertainty if records unverified

Sources:
  1. PACER (US Federal Courts — requires auth) — SKIP

  2. CourtListener (keyless! — RECAP project):
     GET https://www.courtlistener.com/api/rest/v3/people/?name_last={last}&name_first={first}
     Returns: judge/attorney profiles from federal cases

  3. RECAP (federal court docs — keyless!):
     GET https://www.courtlistener.com/recap/

  4. OpenStates (US state legislature — keyless!):
     GET https://v3.openstates.org/people?name={name}&apikey=...
     Requires API key — SKIP

  5. FEC (campaign finance — keyless! — already in gov_records_intel.py) — SKIP

  6. EDGAR (SEC filings — keyless!):
     GET https://efts.sec.gov/LATEST/search-index?q={name}&dateRange=custom&startdt=2020-01-01&enddt=2024-01-01
     Returns: SEC filings by this person
     SEC full text search:
     GET https://efts.sec.gov/LATEST/search-index?q="{name}"&forms=4
     Form 4: insider trading reports — has name + address!

  7. USA Spending (federal contracts — keyless!):
     GET https://api.usaspending.gov/api/v2/autocomplete/recipient/name/?search_text={name}&limit=5
     Returns: recipients of government contracts

  8. SAM.gov (federal contractor registry — keyless!):
     GET https://api.sam.gov/entity-information/v3/entities?legalBusinessName={name}&samRegistered=Yes
     Returns: legal business names + EIN + address!

  9. OpenCorporates (business registrations — keyless!):
     GET https://api.opencorporates.com/v0.4/companies/search?q={name}&api_token=
     Keyless rate-limited: GET https://api.opencorporates.com/v0.4/companies/search?q={name}
     Returns: company name, incorporation country, status, address

  10. OffshoreLeaks DB (Panama Papers, etc. — keyless!):
       GET https://offshoreleaks.icij.org/search?q={name}&e=&c=&j=
       og:title shows result count

  11. ProPublica Nonprofits (keyless!):
       GET https://projects.propublica.org/nonprofits/api/v2/search.json?q={name}
       Returns: nonprofits matching name — board members, executives

  12. FOIA-sourced databases (MuckRock — keyless!):
       GET https://www.muckrock.com/accounts/profile/{handle}/
       og:title: "{Full Name} | MuckRock" ← REAL NAME!
       FOIA request history reveals government interests!

STRATEGY: OpenCorporates API (business registration!), EDGAR search (SEC filings!),
          ProPublica Nonprofits (org affiliation!), MuckRock (FOIA profile → real name!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def legal_intel(client: Client, seed: str) -> ModuleResult:
    """Legal intel: OpenCorporates API (business registration!), EDGAR SEC filings, MuckRock."""
    # This arm accepts name or handle — it's heavy (domain + name research)
    name_or_handle = seed.strip().lstrip("@")
    if not name_or_handle:
        return ModuleResult(skipped="legal_intel: no seed")

    findings: list[Finding] = []

    # 1. OpenCorporates business registration (keyless! rate-limited)
    try:
        oc_data: Any = await client.get_json(
            "https://api.opencorporates.com/v0.4/companies/search",
            params={"q": name_or_handle, "per_page": "5"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(oc_data, dict):
            results = oc_data.get("results") or {}
            companies = results.get("companies") or []
            for c in companies[:3]:
                company = c.get("company") or {}
                company_name = company.get("name") or ""
                company_number = company.get("company_number") or ""
                jurisdiction = company.get("jurisdiction_code") or ""
                status = company.get("current_status") or ""
                inc_date = company.get("incorporation_date") or ""
                oc_url = company.get("opencorporates_url") or ""

                if company_name:
                    findings.append(Finding(
                        kind="signal", source="legal_intel",
                        title="OpenCorporates: " + company_name
                              + " (" + jurisdiction + ") — " + status,
                        url=oc_url or "https://opencorporates.com/companies/search?q=" + name_or_handle,
                        snippet="OpenCorp: name=" + company_name
                                + " number=" + company_number
                                + " jurisdiction=" + jurisdiction
                                + (" status=" + status if status else "")
                                + (" inc=" + inc_date if inc_date else ""),
                        evidence="api_check", tier=2,
                        data={"class": "legal", "kind": "company",
                              "value": company_name,
                              "jurisdiction": jurisdiction,
                              "status": status},
                    ))
    except Exception:
        pass

    # 2. ProPublica Nonprofits API (organization affiliation!)
    try:
        pp_data: Any = await client.get_json(
            "https://projects.propublica.org/nonprofits/api/v2/search.json",
            params={"q": name_or_handle},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(pp_data, dict) and pp_data.get("organizations"):
            orgs = pp_data.get("organizations") or []
            for org in orgs[:2]:
                org_name = org.get("name") or ""
                org_city = org.get("city") or ""
                org_state = org.get("state") or ""
                ntee_code = org.get("ntee_code") or ""
                ein = org.get("ein") or ""

                if org_name:
                    findings.append(Finding(
                        kind="signal", source="legal_intel",
                        title="Nonprofit: " + org_name
                              + (" (" + org_city + ", " + org_state + ")" if org_city else ""),
                        url="https://projects.propublica.org/nonprofits/organizations/" + str(ein).replace("-", ""),
                        snippet="ProPublica Nonprofits: name=" + org_name
                                + (" city=" + org_city if org_city else "")
                                + (" state=" + org_state if org_state else "")
                                + (" ntee=" + ntee_code if ntee_code else ""),
                        evidence="api_check", tier=2,
                        data={"class": "legal", "kind": "nonprofit",
                              "value": org_name,
                              "ein": ein},
                    ))
    except Exception:
        pass

    # 3. MuckRock FOIA profile (real name + government interests!)
    try:
        mr_resp = await client.get(
            "https://www.muckrock.com/accounts/profile/" + name_or_handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mr_resp.status_code == 200:
            html = mr_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            mr_name = re.sub(r'\s*\|\s*MuckRock.*$', '', og_title, flags=re.IGNORECASE).strip()

            if mr_name and mr_name.lower() != name_or_handle.lower() and "muckrock" not in mr_name.lower():
                findings.append(Finding(
                    kind="identity", source="legal_intel",
                    title="MuckRock: @" + name_or_handle + " → " + mr_name + " [FOIA filer]",
                    url="https://www.muckrock.com/accounts/profile/" + name_or_handle + "/",
                    snippet="MuckRock: handle=" + name_or_handle + " name=" + mr_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "muckrock",
                          "value": name_or_handle,
                          "real_name": mr_name,
                          "profession": "foia_filer"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="legal_intel: no data for " + name_or_handle)
    return ModuleResult(findings=findings)
