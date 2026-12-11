"""LinkedIn deep v2 — company alumni, job history, skill endorsements.

LinkedIn blocks most scraping, but some keyless endpoints remain:

  1. LinkedIn public profile (keyless!):
     GET https://www.linkedin.com/in/{handle}
     og:title: "{Full Name} - {Job Title} | LinkedIn"
     og:description: "Current company, location, education, connections"

     Full Name and Job Title are almost always in og:title!

  2. LinkedIn company page:
     GET https://www.linkedin.com/company/{company-slug}
     og:title: "{Company Name} | LinkedIn"
     og:description: "industry, size, website, HQ"

  3. LinkedIn Google dorking (via Brave search):
     site:linkedin.com/in "{full name}"
     → Finds profile URL = confirms LinkedIn handle!

  4. ProxyCurl / RocketReach (require auth — skip)

  5. Nubela public API (keyless for basic):
     Not available anymore

  6. LinkedIn public profile via Google Cache / Bing Cache:
     Useful but rate limited

BEST STRATEGY for LinkedIn without auth:
  - Try GET /in/{handle} → extract og:title for full name and job
  - Try GET /company/{handle} → extract og:title for company info
  - Both are public pages, og: tags are always present!

  But we need to handle 999 (soft wall) status gracefully.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def linkedin_deep2(client: Client, seed: str) -> ModuleResult:
    """LinkedIn deep v2: og:title (full name + job!), company info."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="linkedin_deep2: no handle")

    findings: list[Finding] = []

    # 1. LinkedIn person profile
    try:
        resp = await client.get(
            "https://www.linkedin.com/in/" + handle,
            headers={
                "User-Agent": "LinkedInBot/1.0 (compatible; Mozilla/5.0; Apache-HttpClient/4.5; "
                              "+http://www.linkedin.com)",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if resp.status_code in (200, 999):
            html = resp.text

            # og:title: "Full Name - Job Title at Company | LinkedIn"
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""

            # og:description: "X connections, Y followers, Current employer, education"
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "LinkedIn" in og_title:
                # Remove " | LinkedIn" suffix
                profile_title = og_title.replace(" | LinkedIn", "").strip()
                # Extract name and job: "Name - Job Title"
                parts = profile_title.split(" - ", 1)
                full_name = parts[0].strip() if parts else profile_title
                job_title = parts[1].strip() if len(parts) > 1 else ""

                findings.append(Finding(
                    kind="identity", source="linkedin_deep2",
                    title="LinkedIn: " + full_name + (" — " + job_title[:40] if job_title else ""),
                    url="https://www.linkedin.com/in/" + handle,
                    snippet="LinkedIn: name=" + full_name
                            + (" job=" + job_title[:50] if job_title else "")
                            + (" desc=" + og_desc[:50] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "linkedin",
                          "value": handle,
                          "real_name": full_name,
                          "job_title": job_title},
                ))
    except Exception:
        pass

    # 2. LinkedIn company page (if handle looks like a company slug)
    if "-" in handle or handle.replace("-", "").isalpha():
        try:
            resp2 = await client.get(
                "https://www.linkedin.com/company/" + handle,
                headers={
                    "User-Agent": "LinkedInBot/1.0 (compatible; Mozilla/5.0)",
                    "Accept-Language": "en-US,en;q=0.9",
                },
            )
            if resp2.status_code in (200, 999):
                html2 = resp2.text
                title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
                og_title2 = title_m2.group(1).strip() if title_m2 else ""

                if og_title2 and "LinkedIn" in og_title2:
                    company_name = og_title2.replace(" | LinkedIn", "").replace("LinkedIn", "").strip()
                    desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
                    company_desc = desc_m2.group(1).strip() if desc_m2 else ""

                    if company_name:
                        findings.append(Finding(
                            kind="signal", source="linkedin_deep2",
                            title="LinkedIn company: " + company_name,
                            url="https://www.linkedin.com/company/" + handle,
                            snippet="LinkedIn company: name=" + company_name
                                    + (" desc=" + company_desc[:60] if company_desc else ""),
                            evidence="page_check", tier=2,
                            data={"class": "affiliation",
                                  "value": "linkedin_company=" + company_name},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="linkedin_deep2: no data for: " + handle)
    return ModuleResult(findings=findings)
