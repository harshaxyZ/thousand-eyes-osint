"""Public records intelligence — court filings, voter rolls, property records.

Public records (US-centric but international variants exist):

  1. PACER (US Federal court records):
     Requires auth — skip

  2. CourtListener (keyless!):
     GET https://www.courtlistener.com/api/rest/v3/people/?name_last={last}&name_first={first}&format=json
     Returns: federal judge profiles!

     GET https://www.courtlistener.com/api/rest/v3/dockets/?q={name}&format=json
     Returns: federal court docket search!

  3. Justia (keyless!):
     GET https://cases.justia.com/federal/district-courts?search={name}
     Legal cases mentioning the name

  4. Property records (Zillow/Trulia):
     Not searchable by name without auth

  5. County assessor records:
     Many counties have keyless search:
     GET https://qpublic.schneidercorp.com/Application.aspx?AppID=...
     Complex, state/county specific

  6. Voter registration (varies by state):
     Florida (keyless!):
     GET https://registration.elections.myflorida.com/CheckVoterStatus
     (POST form)

     Ohio voter search (some states have this)

     Not useful without specific state

  7. Business license records:
     OpenCorporates already covers this

  8. FOIA requests:
     muckrock.com has public FOIA request database:
     GET https://www.muckrock.com/api_v1/foia/?q={name}
     Returns: FOIA requests by name!

  9. FEC (Federal Election Commission) campaign finance:
     GET https://api.open.fec.gov/v1/candidates/?q={name}&api_key=DEMO_KEY
     Returns: political candidates with real addresses + financials!
     DEMO_KEY is public and works with rate limiting!

     Donors:
     GET https://api.open.fec.gov/v1/schedules/schedule_a/?contributor_name={name}&api_key=DEMO_KEY
     Returns: political donors with addresses!

  10. OpenSecrets (keyless!):
       https://www.opensecrets.org/donor-lookup/results?name={name}
       Political donations, employer, home city!

STRATEGY: FEC campaign finance (donors with addresses!), CourtListener cases, MuckRock FOIA
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def public_records_intel(client: Client, seed: str) -> ModuleResult:
    """Public records: FEC donor lookup (address!), CourtListener, MuckRock FOIA."""
    seed = seed.strip()
    is_email = "@" in seed and "." in seed.split("@")[-1]

    # For email, use the name part as a search
    name_to_search = seed.split("@")[0].replace(".", " ").replace("_", " ") if is_email else seed
    if len(name_to_search) < 3:
        return ModuleResult(skipped="public_records_intel: too short")

    findings: list[Finding] = []

    # 1. FEC campaign finance donor search (keyless with DEMO_KEY!)
    try:
        fec_data = await client.get_json(
            "https://api.open.fec.gov/v1/schedules/schedule_a/?contributor_name="
            + quote_plus(name_to_search) + "&api_key=DEMO_KEY&per_page=5&sort=-contribution_receipt_date",
        )
        if isinstance(fec_data, dict):
            results = fec_data.get("results") or []
            for item in results[:3]:
                donor_name = item.get("contributor_name") or ""
                city = item.get("contributor_city") or ""
                state = item.get("contributor_state") or ""
                employer = item.get("contributor_employer") or ""
                occupation = item.get("contributor_occupation") or ""
                amount = item.get("contribution_receipt_amount") or ""
                date = (item.get("contribution_receipt_date") or "")[:10]
                recipient = (item.get("committee") or {}).get("name") or ""

                if name_to_search.lower() in donor_name.lower():
                    location = ", ".join([p for p in [city, state] if p])
                    findings.append(Finding(
                        kind="identity", source="public_records_intel",
                        title="FEC donor: " + donor_name
                              + (" (" + location + ")" if location else "")
                              + (" — " + employer if employer else ""),
                        url="https://www.fec.gov/data/receipts/?contributor_name=" + quote_plus(donor_name),
                        snippet="FEC: donor=" + donor_name
                                + (" loc=" + location if location else "")
                                + (" employer=" + employer if employer else "")
                                + (" occupation=" + occupation if occupation else "")
                                + (" amount=$" + str(amount) if amount else "")
                                + (" to=" + recipient[:30] if recipient else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity",
                              "value": "fec_donor=" + donor_name
                                       + " location=" + (location or "?")
                                       + (" employer=" + employer if employer else "")},
                    ))
    except Exception:
        pass

    # 2. CourtListener docket search
    if " " in name_to_search:
        try:
            cl_data = await client.get_json(
                "https://www.courtlistener.com/api/rest/v3/dockets/?q="
                + quote_plus('"' + name_to_search + '"') + "&format=json&page_size=3",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(cl_data, dict):
                results = cl_data.get("results") or []
                count = cl_data.get("count") or 0
                if count > 0:
                    findings.append(Finding(
                        kind="signal", source="public_records_intel",
                        title="CourtListener: " + str(count) + " federal court docket(s) for: " + name_to_search[:40],
                        url="https://www.courtlistener.com/?q=" + quote_plus('"' + name_to_search + '"'),
                        snippet="CourtListener: dockets=" + str(count) + " name=" + name_to_search[:40],
                        evidence="api_check", tier=2,
                        data={"class": "news",
                              "value": "court_dockets=" + str(count) + " name=" + name_to_search[:40]},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="public_records_intel: no public records for: " + name_to_search)
    return ModuleResult(findings=findings)
