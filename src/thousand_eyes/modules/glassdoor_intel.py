"""Glassdoor + LinkedIn company OSINT — employer verification.

When we have an employer name from other arms, we can verify and enrich it:
  1. Clearbit Autocomplete: company name → domain + LinkedIn URL
  2. LinkedIn company page (public HTML): employee count range, industry,
     headquarters location, company size
  3. Glassdoor: company ratings overview (public) → HQ address
  4. Crunchbase public API: funding rounds, founders (if startup)

This arm takes a name (employer name from bio/profile) as seed and
finds the company's official presence.

Also useful when seeding with a domain: find who runs the company.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def glassdoor_intel(client: Client, seed: str) -> ModuleResult:
    """Company/employer OSINT via Clearbit, LinkedIn company, Crunchbase."""
    company_name = seed.strip()
    if not company_name or len(company_name) < 2:
        return ModuleResult(skipped="glassdoor_intel: no company name")

    findings: list[Finding] = []

    # 1. Clearbit Autocomplete (keyless)
    try:
        cb_data = await client.get_json(
            "https://autocomplete.clearbit.com/v1/companies/suggest",
            params={"query": company_name},
            timeout=5.0,
        )
        if isinstance(cb_data, list) and cb_data:
            top = cb_data[0]
            cb_domain = top.get("domain") or ""
            cb_name = top.get("name") or ""
            cb_logo = top.get("logo") or ""

            if cb_name and cb_domain:
                findings.append(Finding(
                    kind="signal", source="glassdoor_intel",
                    title="Company domain: " + cb_domain,
                    url="https://" + cb_domain,
                    snippet="Clearbit: " + cb_name + " → " + cb_domain,
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": cb_name + " (" + cb_domain + ")"},
                    emit_lead={"kind": "domain", "value": cb_domain},
                ))
    except Exception:
        pass

    # 2. LinkedIn company search (public)
    try:
        # LinkedIn company slug is usually company-name-lowercased-hyphenated
        company_slug = re.sub(r"[^a-zA-Z0-9]+", "-", company_name.lower()).strip("-")
        li_resp = await client.get(
            "https://www.linkedin.com/company/" + company_slug + "/",
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=6.0,
            follow_redirects=True,
        )
        if li_resp.status_code == 200:
            html = li_resp.text
            # Company size
            size_m = re.search(r'"employeeCountRange"\s*:\s*\{[^}]*"start"\s*:\s*(\d+)[^}]*"end"\s*:\s*(\d+)', html)
            # Industry
            industry_m = re.search(r'"industry"\s*:\s*"([^"]{2,60})"', html)
            # HQ location
            hq_m = re.search(r'"headquarter"\s*:\s*\{[^}]*"city"\s*:\s*"([^"]{2,60})"[^}]*"country"\s*:\s*"([^"]{2,20})"', html)
            # Employee count
            emp_m = re.search(r'"staffCount"\s*:\s*(\d+)', html)
            # Founded year
            founded_m = re.search(r'"foundedOn"\s*:\s*\{"year"\s*:\s*(\d{4})', html)

            if industry_m:
                industry = industry_m.group(1)
                findings.append(Finding(
                    kind="signal", source="glassdoor_intel",
                    title="LinkedIn company industry: " + industry,
                    url="https://www.linkedin.com/company/" + company_slug,
                    snippet="LinkedIn industry: " + industry + " for " + company_name,
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": "Industry: " + industry},
                ))

            if hq_m:
                hq_city = hq_m.group(1)
                hq_country = hq_m.group(2)
                hq = hq_city + ", " + hq_country
                findings.append(Finding(
                    kind="identity", source="glassdoor_intel",
                    title="LinkedIn HQ: " + hq,
                    url="https://www.linkedin.com/company/" + company_slug,
                    snippet="LinkedIn HQ: " + hq + " for " + company_name,
                    evidence="profile_page", tier=2,
                    data={"class": "geo", "value": hq},
                ))

            if size_m:
                size_range = size_m.group(1) + "-" + size_m.group(2) + " employees"
                findings.append(Finding(
                    kind="signal", source="glassdoor_intel",
                    title="LinkedIn company size: " + size_range,
                    url="https://www.linkedin.com/company/" + company_slug,
                    snippet="Employee count range: " + size_range,
                    evidence="profile_page", tier=3,
                    data={"class": "metric", "value": size_range, "field": "employer"},
                ))
    except Exception:
        pass

    # 3. Crunchbase company search (public)
    try:
        cb_resp = await client.get(
            "https://www.crunchbase.com/v4/data/entities/organizations/" + company_slug,
            params={"field_ids": "short_description,founded_on,location_identifiers,num_employees_enum"},
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                              "(KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept": "application/json",
            },
            timeout=5.0,
        )
        if cb_resp.status_code == 200:
            cb_json = cb_resp.json()
            props = (cb_json.get("properties") or {})
            desc = props.get("short_description") or ""
            founded = props.get("founded_on") or {}
            locs = props.get("location_identifiers") or []
            if desc:
                findings.append(Finding(
                    kind="signal", source="glassdoor_intel",
                    title="Crunchbase: " + desc[:60],
                    url="https://www.crunchbase.com/organization/" + company_slug,
                    snippet="Crunchbase description: " + desc[:200],
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": desc[:200]},
                ))
            if locs:
                for loc in locs[:2]:
                    loc_name = loc.get("value") or ""
                    if loc_name:
                        findings.append(Finding(
                            kind="identity", source="glassdoor_intel",
                            title="Crunchbase location: " + loc_name,
                            url="https://www.crunchbase.com/organization/" + company_slug,
                            snippet="Crunchbase org location: " + loc_name,
                            evidence="profile_page", tier=2,
                            data={"class": "geo", "value": loc_name},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="glassdoor_intel: no data for company: " + company_name)
    return ModuleResult(findings=findings)
