"""LinkedIn company + org intelligence OSINT.

LinkedIn company pages are public and reveal:
  1. Company name, tagline, description
  2. Industry, company type (public/private/nonprofit)
  3. Company size range (employees)
  4. HQ location (city, country)
  5. Founded year
  6. Website URL (official domain → domain arm trigger)
  7. Specialties (product/service fingerprint)
  8. Social URLs

This arm is triggered when we have a company name or domain and need
to find the LinkedIn company presence.

Also covers Crunchbase free API for startup intelligence:
  - Funding stage, latest round amount
  - Short description
  - HQ location
  - Website URL

Combined with glassdoor_intel, this gives complete employer picture.
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def linkedin_company(client: Client, seed: str) -> ModuleResult:
    """LinkedIn company page + Crunchbase startup intelligence."""
    query = seed.strip()
    if not query:
        return ModuleResult(skipped="linkedin_company: no query")

    # For domain seeds, strip to just the domain name for search
    if "." in query and "/" not in query:
        company_name = query.split(".")[0]  # e.g. google.com → google
    else:
        company_name = query

    findings: list[Finding] = []

    # 1. LinkedIn company page via HTML scrape
    # LinkedIn company pages at /company/{slug}
    # Try the company name as slug directly first
    slug_guess = re.sub(r'[^a-z0-9-]', '-', company_name.lower()).strip('-')

    for slug in [slug_guess, company_name.lower().replace(" ", "-")]:
        try:
            resp = await client.get(
                "https://www.linkedin.com/company/" + slug,
                headers={
                    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                                  "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                },
                timeout=5.0,
                follow_redirects=True,
            )
            if resp.status_code == 200:
                html = resp.text
                og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
                og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)
                size_m = re.search(r'"staffCountRange"\s*:\s*"([^"]{3,30})"', html)
                ind_m = re.search(r'"industryName"\s*:\s*"([^"]{3,80})"', html)
                loc_m = re.search(r'"localizedHeadquarter"\s*:\s*"([^"]{3,80})"', html)
                web_m = re.search(r'"companyPageUrl"\s*:\s*"([^"]{5,100})"', html)
                spec_m = re.search(r'"specialties"\s*:\s*\[([^\]]{5,300})\]', html)
                followers_m = re.search(r'"followerCount"\s*:\s*(\d+)', html)

                li_name = ""
                if og_title_m:
                    li_name = og_title_m.group(1).replace(" | LinkedIn", "").strip()

                if li_name:
                    findings.append(Finding(
                        kind="signal", source="linkedin_company",
                        title="LinkedIn Company: " + li_name,
                        url="https://www.linkedin.com/company/" + slug,
                        snippet="LinkedIn company page: " + li_name,
                        evidence="profile_page", tier=2,
                        data={"class": "employer", "value": li_name},
                    ))
                    if og_desc_m:
                        desc = og_desc_m.group(1)[:200]
                        findings.append(Finding(
                            kind="signal", source="linkedin_company",
                            title="LinkedIn Company description: " + desc[:60],
                            url="https://www.linkedin.com/company/" + slug,
                            snippet="desc=" + desc,
                            evidence="profile_page", tier=3,
                            data={"class": "bio", "value": desc},
                        ))
                    if size_m:
                        findings.append(Finding(
                            kind="signal", source="linkedin_company",
                            title="LinkedIn Company size: " + size_m.group(1),
                            url="https://www.linkedin.com/company/" + slug,
                            snippet="employees=" + size_m.group(1),
                            evidence="profile_page", tier=2,
                            data={"class": "metric", "value": size_m.group(1) + " employees"},
                        ))
                    if ind_m:
                        findings.append(Finding(
                            kind="signal", source="linkedin_company",
                            title="LinkedIn Company industry: " + ind_m.group(1),
                            url="https://www.linkedin.com/company/" + slug,
                            snippet="industry=" + ind_m.group(1),
                            evidence="profile_page", tier=2,
                            data={"class": "metric", "value": "industry=" + ind_m.group(1)},
                        ))
                    break
        except Exception:
            continue

    # 2. Crunchbase free company search
    try:
        cb_data = await client.get_json(
            "https://autocomplete.crunchbase.com/v4/data/autocomplete",
            params={"query": company_name, "collection_ids": "organizations"},
            headers={
                "User-Agent": "Mozilla/5.0",
                "X-cb-user-key": "",  # graceful without key
            },
            timeout=4.0,
        )
        if isinstance(cb_data, dict):
            orgs = (cb_data.get("entities") or [])[:2]
            for org in orgs:
                identifier = (org.get("identifier") or {})
                cb_name = identifier.get("value") or ""
                cb_slug = identifier.get("permalink") or ""
                short_desc = org.get("short_description") or ""

                if cb_name:
                    findings.append(Finding(
                        kind="signal", source="linkedin_company",
                        title="Crunchbase: " + cb_name + (
                            " — " + short_desc[:50] if short_desc else ""),
                        url="https://www.crunchbase.com/organization/" + cb_slug,
                        snippet="Crunchbase: " + cb_name + " " + short_desc[:100],
                        evidence="profile_page", tier=2,
                        data={"class": "employer", "value": cb_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="linkedin_company: no company data for: " + query)
    return ModuleResult(findings=findings)
