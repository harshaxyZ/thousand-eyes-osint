"""Workplace intelligence — finding company affiliations from public signals.

Sources that reveal where someone works:
  1. LinkedIn (already covered) but extend with:
     - Company page employees section
     - Job title extraction

  2. GitHub organization membership:
     - Already extracted in github_org_deep
     - Here: map org to company name via org description + website

  3. Email domain → company mapping:
     - GET https://autocomplete.clearbit.com/v1/companies/suggest?query={domain}
     - Returns: company name, logo, industry, employees estimate
     - Keyless! Used by many browser extensions

  4. Hunter.io domain stats (keyless count):
     GET https://hunter.io/api/v2/domain-search?domain={domain}&limit=1&api_key=1
     Returns: total email count for domain (business signal)

  5. Crunchbase (org search):
     GET https://www.crunchbase.com/v4/data/organizations/{org-slug}
     Keyless HTML scrape: funding, employees, description

  6. SpyOnWeb via email domain:
     GET https://spyonweb.com/{domain}
     Shows other sites owned by company

  7. LinkedIn company reverse search:
     GET https://www.linkedin.com/company/{handle}/people
     (Requires auth — skip)
     But: Keyless: og:description sometimes shows headcount

  8. Indeed company page:
     GET https://www.indeed.com/cmp/{company}/reviews
     Keyless: rating, review count, company info

  9. Glassdoor (company info, keyless):
     GET https://www.glassdoor.com/Overview/Working-at-{company}
     Returns: rating, employee count, industry

  10. Clearbit company API (keyless autocomplete):
     GET https://autocomplete.clearbit.com/v1/companies/suggest?query={name_or_domain}
     Returns: JSON with name, domain, logo, type, industry
     This is 100% keyless!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def workplace_intel(client: Client, seed: str) -> ModuleResult:
    """Workplace intelligence: Clearbit company lookup, email domain → company."""
    # This arm takes a domain or name as seed
    seed_clean = seed.strip()
    if not seed_clean:
        return ModuleResult(skipped="workplace_intel: no seed")

    findings: list[Finding] = []

    # 1. Clearbit company autocomplete (keyless!)
    # Try as company name first
    try:
        cb_resp = await client.get_json(
            "https://autocomplete.clearbit.com/v1/companies/suggest",
            params={"query": seed_clean},
            timeout=4.0,
        )
        if isinstance(cb_resp, list) and cb_resp:
            for company in cb_resp[:2]:
                cb_name = company.get("name") or ""
                cb_domain = company.get("domain") or ""
                cb_logo = company.get("logo") or ""

                if cb_name and cb_domain:
                    findings.append(Finding(
                        kind="signal", source="workplace_intel",
                        title="Clearbit: " + cb_name + " (" + cb_domain + ")",
                        url="https://" + cb_domain,
                        snippet="Clearbit company: name=" + cb_name + " domain=" + cb_domain,
                        evidence="api_check", tier=1,
                        data={"class": "employer", "value": cb_name,
                              "domain": cb_domain},
                    ))
    except Exception:
        pass

    # 2. If domain-like, get more company detail
    domain = ""
    if "." in seed_clean and " " not in seed_clean:
        domain = seed_clean.lower().split("/")[0]
    elif "@" in seed_clean:
        domain = seed_clean.split("@")[1].lower()

    if domain:
        # Email pattern: common patterns for this domain
        try:
            hunter_resp = await client.get(
                "https://hunter.io/api/v2/domain-search",
                params={"domain": domain, "limit": "1"},
                timeout=4.0,
            )
            if hunter_resp.status_code == 200:
                hunter_data = hunter_resp.json()
                if isinstance(hunter_data, dict):
                    data = hunter_data.get("data") or {}
                    total = data.get("total") or 0
                    org = data.get("organization") or ""
                    email_pattern = data.get("pattern") or ""

                    if total > 0 or org:
                        findings.append(Finding(
                            kind="signal", source="workplace_intel",
                            title="Hunter.io: " + (org or domain) + " — "
                                  + str(total) + " emails indexed",
                            url="https://hunter.io/domain-search/" + domain,
                            snippet="Hunter: org=" + org + " pattern=" + email_pattern
                                    + " total=" + str(total),
                            evidence="api_check", tier=1,
                            data={"class": "employer", "value": org or domain,
                                  "email_pattern": email_pattern},
                        ))

                        if email_pattern:
                            findings.append(Finding(
                                kind="signal", source="workplace_intel",
                                title="Email pattern for " + domain + ": " + email_pattern,
                                url="https://hunter.io/domain-search/" + domain,
                                snippet="Hunter: email format for " + domain + " = " + email_pattern,
                                evidence="api_check", tier=1,
                                data={"class": "pattern", "value": email_pattern},
                            ))
        except Exception:
            pass

        # Clearbit logo API - confirms domain is a real company
        try:
            logo_resp = await client.get(
                "https://logo.clearbit.com/" + domain,
                timeout=3.0,
                follow_redirects=True,
            )
            if logo_resp.status_code == 200 and logo_resp.headers.get("content-type", "").startswith("image"):
                # Domain has a logo on Clearbit = confirmed real company
                if not any("clearbit" in str(f.url) for f in findings):
                    # Try to get name
                    try:
                        cb2 = await client.get_json(
                            "https://autocomplete.clearbit.com/v1/companies/suggest",
                            params={"query": domain},
                            timeout=3.0,
                        )
                        if isinstance(cb2, list) and cb2:
                            company_name = cb2[0].get("name") or domain
                            findings.append(Finding(
                                kind="signal", source="workplace_intel",
                                title="Company confirmed: " + company_name + " (" + domain + ")",
                                url="https://" + domain,
                                snippet="Clearbit logo confirmed company: " + company_name,
                                evidence="api_check", tier=2,
                                data={"class": "employer", "value": company_name},
                            ))
                    except Exception:
                        pass
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="workplace_intel: no company data for: " + seed_clean)
    return ModuleResult(findings=findings)
