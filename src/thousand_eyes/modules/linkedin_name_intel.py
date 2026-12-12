"""LinkedIn public intelligence — extract real name + job title + company from public profiles."""
from __future__ import annotations
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def linkedin_name_intel(client: Client, seed: str) -> ModuleResult:
    """LinkedIn: handle → real name + job title + company via public profile."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="linkedin_name_intel: no handle")

    findings: list[Finding] = []

    # LinkedIn vanity URL profile
    urls_to_try = [
        f"https://www.linkedin.com/in/{handle}",
        f"https://www.linkedin.com/pub/{handle}",
    ]

    for url in urls_to_try:
        try:
            resp = await client.get(
                url,
                headers={
                    "User-Agent": "LinkedInBot/1.0 (compatible; Mozilla/5.0; "
                                  "Jakarta Commons-HttpClient/3.1 +"
                                  "http://www.linkedin.com)",
                    "Accept-Language": "en-US,en;q=0.9",
                },
            )
            if resp.status_code == 404:
                continue
            if resp.status_code in (200, 999):  # 999 = LinkedIn bot detection, still has data
                html = resp.text

                # LinkedIn og:title: "Name - Job Title - Company | LinkedIn"
                og_title_m = re.search(
                    r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']+)["\']',
                    html, re.IGNORECASE) or re.search(
                    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:title["\']',
                    html, re.IGNORECASE)
                og_desc_m = re.search(
                    r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']+)["\']',
                    html, re.IGNORECASE) or re.search(
                    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:description["\']',
                    html, re.IGNORECASE)

                real_name = ""
                job_title = ""
                company = ""

                if og_title_m:
                    raw = og_title_m.group(1).strip()
                    # Strip " | LinkedIn" suffix
                    raw = re.sub(r'\s*\|\s*LinkedIn$', '', raw, flags=re.IGNORECASE).strip()
                    # Format: "Name - Job Title - Company Name"
                    parts = [p.strip() for p in raw.split(' - ') if p.strip()]
                    if parts:
                        real_name = parts[0]
                        if len(parts) >= 2:
                            job_title = parts[1]
                        if len(parts) >= 3:
                            company = parts[2]

                if og_desc_m:
                    desc = og_desc_m.group(1).strip()
                    # May contain "View Name's profile on LinkedIn, the world's largest professional community."
                    name_m = re.match(r"View (.+?)'s profile on LinkedIn", desc, re.IGNORECASE)
                    if name_m and not real_name:
                        real_name = name_m.group(1).strip()

                # JSON-LD schema.org/Person
                jsonld_m = re.search(
                    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
                    html, re.DOTALL | re.IGNORECASE)
                if jsonld_m:
                    try:
                        import json
                        ld = json.loads(jsonld_m.group(1))
                        if isinstance(ld, dict) and ld.get("@type") == "Person":
                            real_name = real_name or ld.get("name", "")
                            job_title = job_title or ld.get("jobTitle", "")
                            works_for = ld.get("worksFor", {})
                            if isinstance(works_for, dict):
                                company = company or works_for.get("name", "")
                    except Exception:
                        pass

                if real_name and real_name.lower() != handle.lower():
                    snippet_parts = [f"name={real_name}"]
                    if job_title:
                        snippet_parts.append(f"title={job_title}")
                    if company:
                        snippet_parts.append(f"company={company}")

                    # Account finding — routes to "network" section (section 8)
                    findings.append(Finding(
                        kind="account", source="linkedin_name_intel",
                        title=f"LinkedIn: {handle} → {real_name}" +
                              (f" @ {company}" if company else ""),
                        url=url,
                        snippet="LinkedIn: " + " | ".join(snippet_parts),
                        evidence="page_check", tier=1,
                        data={"class": "account", "platform": "linkedin",
                              "value": handle, "real_name": real_name,
                              "display_name": real_name,
                              "job_title": job_title, "company": company},
                    ))

                    # Name finding — routes to "full_name" (section 1) when email-keyed
                    findings.append(Finding(
                        kind="identity", source="linkedin_name_intel",
                        title=f"LinkedIn name: {real_name}",
                        url=url,
                        snippet=f"LinkedIn @{handle} real name: {real_name}",
                        evidence="page_check", tier=1,
                        data={"class": "name", "platform": "linkedin", "value": real_name},
                    ))

                    # Job title finding — routes to "occupation" (section 6)
                    if job_title:
                        findings.append(Finding(
                            kind="record", source="linkedin_name_intel",
                            title=f"LinkedIn job title: {job_title}",
                            url=url,
                            snippet=f"LinkedIn @{handle} job title: {job_title}",
                            evidence="page_check", tier=1,
                            data={"class": "record", "field": "occupation",
                                  "platform": "linkedin", "value": job_title},
                        ))

                    # Employer finding — routes to "employer" (section 6)
                    if company:
                        findings.append(Finding(
                            kind="record", source="linkedin_name_intel",
                            title=f"LinkedIn employer: {company}",
                            url=url,
                            snippet=f"LinkedIn @{handle} employer: {company}",
                            evidence="page_check", tier=1,
                            data={"class": "record", "field": "employer",
                                  "platform": "linkedin", "value": company},
                        ))

                    break  # Got data, don't try the other URL
        except Exception:
            continue

    if not findings:
        return ModuleResult(error=f"linkedin_name_intel: no data for {handle}")
    return ModuleResult(findings=findings)
