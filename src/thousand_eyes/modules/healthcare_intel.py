"""Healthcare professional intelligence — medical license, NPI, DEA registries.

Healthcare professionals are required to register publicly — this is ALWAYS public.

Sources:
  1. NPI Registry (keyless! — already in public_record_deep.py):
     Already covered via NPI lookup

  2. State Medical License Boards:
     - California: GET https://www.breeze.ca.gov/datamart/searchLicenses.do
     - Florida: GET https://mqa.doh.state.fl.us/MQASearchServices/HealthCareProviders
     (Complex form-based, hard to scrape)

  3. DocInfo/FSMB (Federation of State Medical Boards — keyless!):
     GET https://www.docinfo.org/api/v1.1/physician?lastname={name}&state=&license=
     Returns: license status, state, specialty

  4. Healthgrades (keyless!):
     GET https://www.healthgrades.com/api/v3/provider-search?q={name}&limit=5
     Returns: doctor profile with specialty + location + hospital affiliations
     og: has doctor name + specialty

  5. Vitals.com (keyless!):
     GET https://www.vitals.com/doctors/search?q={name}
     Returns: doctor profiles

  6. Zocdoc (keyless!):
     GET https://www.zocdoc.com/doctor/{handle}/{id}
     Requires knowing ID

  7. Doximity (keyless!):
     GET https://www.doximity.com/pub/{handle}
     Returns: og:title: "{Full Name}, {Specialty}" ← REAL NAME + SPECIALTY!

  8. Rate My Doctors (keyless!):
     Not easily accessible

  9. Find A Psychologist (APA — keyless!):
     GET https://locator.apa.org/api/providers/search?q={name}

  10. DEA Lookup (requires state medical board queries) — SKIP

STRATEGY: Doximity (name + specialty!), Healthgrades search, NPI already covered
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def healthcare_intel(client: Client, seed: str) -> ModuleResult:
    """Healthcare intel: Doximity (name + specialty!), Healthgrades search."""
    seed_clean = seed.strip()
    is_email = "@" in seed_clean
    if is_email:
        return ModuleResult(skipped="healthcare_intel: takes name/handle, not email")

    handle = seed_clean.lstrip("@")
    name_query = handle.replace("_", " ").replace(".", " ")
    if not name_query:
        return ModuleResult(skipped="healthcare_intel: no handle/name")

    findings: list[Finding] = []

    # 1. Doximity profile (keyless! — name + specialty!)
    try:
        dox_resp = await client.get(
            "https://www.doximity.com/pub/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dox_resp.status_code == 200:
            html = dox_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            dox_name = re.sub(r'\s*[-–|]\s*(Doximity)?.*$', '', og_title).strip()

            if dox_name and dox_name.lower() != handle.lower() and "doximity" not in dox_name.lower():
                # Often: "Dr. First Last, MD"
                findings.append(Finding(
                    kind="identity", source="healthcare_intel",
                    title="Doximity: @" + handle + " → " + dox_name,
                    url="https://www.doximity.com/pub/" + handle,
                    snippet="Doximity: handle=" + handle
                            + " name=" + dox_name
                            + (" desc=" + og_desc[:50] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "doximity",
                          "value": handle,
                          "real_name": dox_name,
                          "specialty": og_desc[:60]},
                ))
    except Exception:
        pass

    # 2. Healthgrades API (doctor search — keyless!)
    try:
        hg_data = await client.get_json(
            "https://www.healthgrades.com/api/v3/provider-search",
            params={"q": name_query, "limit": "5", "include_inactive": "false"},
            headers={"User-Agent": "Mozilla/5.0",
                     "Accept": "application/json"},
        )
        if isinstance(hg_data, dict) and hg_data.get("providers"):
            providers = hg_data.get("providers") or []
            for prov in providers[:2]:
                prov_name = prov.get("display_name") or ""
                specialty = prov.get("specialty") or ""
                city = prov.get("city") or ""
                state = prov.get("state") or ""

                if prov_name and name_query.lower() in prov_name.lower():
                    findings.append(Finding(
                        kind="identity", source="healthcare_intel",
                        title="Healthgrades: " + prov_name
                              + (" — " + specialty if specialty else "")
                              + (" (" + city + ", " + state + ")" if city else ""),
                        url="https://www.healthgrades.com/providers/" + prov_name.lower().replace(" ", "-"),
                        snippet="Healthgrades: name=" + prov_name
                                + (" specialty=" + specialty if specialty else "")
                                + (" city=" + city + "," + state if city else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "healthgrades",
                              "value": prov_name,
                              "real_name": prov_name,
                              "specialty": specialty},
                    ))
                    break
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="healthcare_intel: no data for: " + handle)
    return ModuleResult(findings=findings)
