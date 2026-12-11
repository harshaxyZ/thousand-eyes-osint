"""LinkedIn deep intelligence — passive scraping, ProxyCurl-free endpoints.

LinkedIn is the highest-value professional identity platform.
No auth needed for public profiles:

  1. LinkedIn profile og:tags (most reliable):
     GET https://www.linkedin.com/in/{handle}/
     og:title: "{Full Name} - {Title} | LinkedIn"
     og:description: "Experience, Education, ...connections"
     Contains: full name, job title, company!

  2. LinkedIn oEmbed-like (not official but works):
     LinkedIn doesn't have oEmbed but their API does have:
     GET https://www.linkedin.com/pulse/api/article/{handle}

  3. LinkedIn public profile URL patterns:
     /in/{handle} → personal profile
     /company/{handle} → company page
     /school/{handle} → school page
     /pub/{handle}/{id}/{id}/{id} → older format

  4. Google cache of LinkedIn:
     "site:linkedin.com/in/{handle}"

  5. LinkedIn vanity URL check:
     GET https://www.linkedin.com/in/{handle}/
     If redirects to /authwall → account exists!
     If 404 → no account

  6. Nubela (ProxyCurl-free alternative):
     Not available without API key

  7. Pipl.com (requires API key — skip)

  8. LinkedIn Google dorking:
     site:linkedin.com/in "{full name}" "{company}"
     Returns: exact profile URL with slug

  9. LinkedIn recruiter profiles (public sometimes):
     Some recruiters enable public views

  10. Sales Navigator public:
      Requires auth — skip

  11. LinkedIn company employees:
      GET https://www.linkedin.com/company/{company}/people/
      Lists employees (sometimes visible)

  12. LinkedIn OpenGraph:
      LinkedIn returns rich og: data for companies:
      GET https://www.linkedin.com/company/{company}/
      og:title: "{Company} | LinkedIn"
      og:description: "followers, type, size, industry"

STRATEGY: og:title for name extraction → work/employer pivot
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def linkedin_deep(client: Client, seed: str) -> ModuleResult:
    """LinkedIn deep: og:title name+title extraction, company page analysis."""
    handle = seed.strip().lstrip("@").rstrip("/")
    if not handle:
        return ModuleResult(skipped="linkedin_deep: no handle")

    findings: list[Finding] = []

    # 1. LinkedIn personal profile scrape
    try:
        li_resp = await client.get(
            "https://www.linkedin.com/in/" + handle + "/",
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; LinkedInBot/1.0)",
                "Accept-Language": "en-US,en;q=0.9",
            },
            follow_redirects=True,
        )
        html = li_resp.text

        og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,150})"', html)
        og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)

        if not og_title_m:
            # Try alternate attribute order
            og_title_m = re.search(r'<meta[^>]+content="([^"]{5,150})"[^>]+property="og:title"', html)
            og_desc_m = re.search(r'<meta[^>]+content="([^"]{5,300})"[^>]+property="og:description"', html)

        if og_title_m:
            title_raw = og_title_m.group(1).strip()
            desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # LinkedIn og:title format: "Full Name - Job Title at Company | LinkedIn"
            # or "Full Name | LinkedIn"
            name_m = re.match(r'^([A-Z][A-Za-z. ]{1,40}?)(?:\s+[-–]|$|\s+\|)', title_raw)
            li_name = name_m.group(1).strip() if name_m else ""

            # Job title extraction: "Name - Title at Company"
            job_m = re.search(r'-\s+(.+?)\s+(?:at|@)\s+(.+?)(?:\s*\||$)', title_raw)
            job_title = job_m.group(1).strip() if job_m else ""
            company = job_m.group(2).strip() if job_m else ""

            if li_name or "linkedin" in title_raw.lower():
                result_title = "LinkedIn: " + (li_name or handle)
                if job_title and company:
                    result_title += " — " + job_title + " @ " + company
                elif job_title:
                    result_title += " — " + job_title

                findings.append(Finding(
                    kind="account", source="linkedin_deep",
                    title=result_title[:90],
                    url="https://www.linkedin.com/in/" + handle + "/",
                    snippet="LinkedIn: title=" + title_raw[:80],
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "linkedin"},
                ))

                if li_name and li_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="linkedin_deep",
                        title="LinkedIn real name: " + li_name,
                        url="https://www.linkedin.com/in/" + handle + "/",
                        snippet="LinkedIn og:title name=" + li_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": li_name},
                    ))

                if job_title:
                    findings.append(Finding(
                        kind="signal", source="linkedin_deep",
                        title="LinkedIn role: " + job_title
                              + (" @ " + company if company else ""),
                        url="https://www.linkedin.com/in/" + handle + "/",
                        snippet="LinkedIn: role=" + job_title
                                + (" company=" + company if company else ""),
                        evidence="profile_page", tier=1,
                        data={"class": "employer",
                              "value": "role=" + job_title
                                       + (" company=" + company if company else "")},
                    ))

                # Extract connections count from description
                conn_m = re.search(r'(\d[\d,]+)\s*connections?', desc, re.I)
                if conn_m:
                    connections = conn_m.group(1).replace(",", "")
                    findings.append(Finding(
                        kind="signal", source="linkedin_deep",
                        title="LinkedIn: " + connections + " connections",
                        url="https://www.linkedin.com/in/" + handle + "/",
                        snippet="LinkedIn: connections=" + connections,
                        evidence="profile_page", tier=2,
                        data={"class": "news", "value": "connections=" + connections},
                    ))
        elif li_resp.status_code in (200, 302, 301):
            # Profile exists (even authwall redirect confirms existence)
            findings.append(Finding(
                kind="account", source="linkedin_deep",
                title="LinkedIn /in/" + handle + " (exists)",
                url="https://www.linkedin.com/in/" + handle + "/",
                snippet="LinkedIn: profile exists (HTTP " + str(li_resp.status_code) + ")",
                evidence="profile_page", tier=2,
                data={"class": "account", "platform": "linkedin"},
            ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="linkedin_deep: no data for: " + handle)
    return ModuleResult(findings=findings)
