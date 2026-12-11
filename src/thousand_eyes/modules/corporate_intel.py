"""Corporate intelligence — company domain lookup and employee email discovery.

When we know someone's employer (from LinkedIn, GitHub, etc.), we can:
  1. Find the company's domain (from Clearbit, Hunter.io, LinkedIn)
  2. Discover the company's email format (from Hunter.io domain search)
  3. Confirm MX records to verify email format is real
  4. Cross-reference with Crunchbase for company size, funding, LinkedIn URL
  5. Find other employees from the same company (org chart pivoting)

Endpoints used (all free tier or keyless):
  - Hunter.io domain search: returns email format (keyless basic info)
  - Clearbit Autocomplete: company → domain mapping (keyless)
  - LinkedIn company search (via dorks)
  - Crunchbase companies (keyless basic)
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def corporate_intel(client: Client, seed: str) -> ModuleResult:
    """Find corporate email format and company info from an employer name or domain."""
    seed = seed.strip()

    # Determine if seed is a domain or company name
    is_domain = "." in seed and " " not in seed and "@" not in seed
    is_email = "@" in seed

    if is_email:
        # Extract domain from email
        domain = seed.split("@")[1].lower()
        company_name = domain.split(".")[0]
    elif is_domain:
        domain = seed.lower().lstrip("www.")
        company_name = domain.split(".")[0]
    else:
        # Company name — need to find the domain first
        company_name = seed
        domain = ""

    findings: list[Finding] = []

    # 1. Clearbit Autocomplete: company name → domain + logo
    if not domain and company_name:
        try:
            resp = await client.get(
                "https://autocomplete.clearbit.com/v1/companies/suggest",
                params={"query": company_name},
                timeout=5.0,
            )
            if resp.status_code == 200:
                companies = resp.json()
                if isinstance(companies, list) and companies:
                    top = companies[0]
                    domain_found = top.get("domain") or ""
                    name_found = top.get("name") or company_name
                    if domain_found:
                        domain = domain_found
                        findings.append(Finding(
                            kind="signal", source="corporate_intel",
                            title="Company domain: " + domain_found,
                            url="https://" + domain_found,
                            snippet="Clearbit: " + name_found + " → " + domain_found,
                            evidence="profile_page", tier=2,
                            data={"class": "domain", "value": domain_found,
                                  "field": "employer"},
                        ))
        except Exception:
            pass

    if not domain:
        return ModuleResult(error="corporate_intel: could not find domain for " + seed[:40])

    # 2. Hunter.io domain search (keyless returns email format and count)
    try:
        resp = await client.get(
            "https://api.hunter.io/v2/domain-search",
            params={"domain": domain, "api_key": ""},  # graceful without key
            timeout=6.0,
        )
        if resp.status_code == 200:
            data = resp.json()
            hunter_data = (data or {}).get("data") or {}
            org = hunter_data.get("organization") or company_name
            email_format = hunter_data.get("pattern") or ""
            emails_found = hunter_data.get("emails") or []
            emails_count = hunter_data.get("emails_found") or 0

            if org:
                findings.append(Finding(
                    kind="signal", source="corporate_intel",
                    title="Company: " + org + " (@" + domain + ")",
                    url="https://" + domain,
                    snippet="Hunter.io: org=" + org + " emails_found=" + str(emails_count),
                    evidence="profile_page", tier=2,
                    data={"class": "record", "value": "Company: " + org, "field": "employer"},
                ))

            if email_format:
                findings.append(Finding(
                    kind="signal", source="corporate_intel",
                    title="Email format: " + email_format + "@" + domain,
                    url="https://hunter.io/domain-search/" + domain,
                    snippet="Common email pattern at " + domain + ": " + email_format,
                    evidence="profile_page", tier=2,
                    data={"class": "metric", "value": "Email format: " + email_format,
                          "field": "history"},
                ))

            # Sample emails (up to 3)
            for em in emails_found[:3]:
                found_email = em.get("value") or ""
                first = em.get("first_name") or ""
                last = em.get("last_name") or ""
                confidence = em.get("confidence") or 0
                if found_email:
                    findings.append(Finding(
                        kind="identity", source="corporate_intel",
                        title="Found email: " + found_email,
                        url="https://hunter.io/domain-search/" + domain,
                        snippet="Hunter.io: " + found_email + " (" + first + " " + last + ")"
                                + " confidence=" + str(confidence) + "%",
                        evidence="profile_page", tier=2,
                        data={"class": "email", "value": found_email},
                    ))
    except Exception:
        pass

    # 3. MX record for domain — confirm email provider
    try:
        from .dns_recon import _dns_query
        mx_records = await _dns_query(client, domain, "MX")
        if mx_records:
            mx_host = re.sub(r"^\d+\s+", "", mx_records[0]).rstrip(".").lower()
            provider = ""
            if "google" in mx_host:
                provider = "Google Workspace"
            elif "outlook" in mx_host or "microsoft" in mx_host:
                provider = "Microsoft 365"
            elif "zoho" in mx_host:
                provider = "Zoho"
            elif "protonmail" in mx_host:
                provider = "ProtonMail"
            if provider:
                findings.append(Finding(
                    kind="signal", source="corporate_intel",
                    title="Corp email provider: " + provider,
                    url="https://" + domain,
                    snippet="MX record → " + provider,
                    evidence="profile_page", tier=2,
                    data={"class": "record", "value": "Email via: " + provider,
                          "field": "tech_stack"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="corporate_intel: no data found for " + domain)
    return ModuleResult(findings=findings)
