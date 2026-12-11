"""LinkedIn intelligence — enhanced scrape + SalesNavigator + ProxyCurl-free.

LinkedIn is the highest-value professional identity source but also
the most guarded. Multiple keyless approaches:
  1. Direct LinkedIn profile scrape:
     https://www.linkedin.com/in/{slug}
     Extract from og:description: "X connections | Y followers | Location"
     og:title: "Name - Title at Company"
     JSON-LD: @type Person → name, jobTitle, worksFor

  2. LinkedIn public person search:
     https://www.linkedin.com/search/results/people/?keywords={query}
     Scrape first result: name, title, company, location

  3. LinkedIn company endpoint:
     https://www.linkedin.com/company/{slug}/
     Extract: employees, industry, headquarters, website

  4. LinkedIn public posts (via Google cache):
     site:linkedin.com/in/{slug} "{keyword}"
     Finds posts mentioning specific topics → tech stack, interests

  5. LinkedIn Sales Navigator (requires login) — SKIP

  6. Cross-reference: LinkedIn handle from GitHub profile
     (GitHub often links LinkedIn in bio/website)

  7. ContactOut / RocketReach (require key) — SKIP keyless

  8. Nubela/ProxyCurl free endpoint:
     GET https://nubela.co/proxycurl/api/v2/linkedin?linkedin_profile_url={url}
     Requires paid key — skip

  9. Apollo.io (keyless community):
     GET https://app.apollo.io/api/v1/people/match (requires auth)
     Skip

  10. LinkedIn Alumni search:
     https://www.linkedin.com/school/{school-id}/people/
     Keyless list of alumni with current job titles

The og:title format: "Name - Job Title at Company | LinkedIn"
The og:description: "View Name's professional profile on LinkedIn"
Plus structured data embedded in page JSON.
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def linkedin_intel(client: Client, seed: str) -> ModuleResult:
    """Enhanced LinkedIn profile intelligence."""
    # Seed can be slug (from URL), name, or email
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="linkedin_intel: no seed")

    findings: list[Finding] = []

    # Normalize to slug
    slug = seed.lstrip("@").replace(" ", "-").lower()

    # 1. Direct profile scrape
    try:
        li_resp = await client.get(
            "https://www.linkedin.com/in/" + slug,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept": "text/html",
            },
            timeout=6.0,
            follow_redirects=True,
        )
        if li_resp.status_code == 200:
            html = li_resp.text
            # OG tags
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,150})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,300})"', html)

            # JSON-LD Person
            jsonld_m = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)

            profile_name = ""
            job_title = ""
            company = ""
            location = ""
            connections = ""

            if og_title_m:
                raw = og_title_m.group(1)
                # "Name - Job Title at Company | LinkedIn"
                # or "Name | LinkedIn"
                parts = raw.replace(" | LinkedIn", "").split(" - ", 1)
                profile_name = parts[0].strip()
                if len(parts) > 1:
                    job_part = parts[1].strip()
                    at_m = re.search(r'^(.+?)\s+at\s+(.+)$', job_part, re.I)
                    if at_m:
                        job_title = at_m.group(1).strip()
                        company = at_m.group(2).strip()
                    else:
                        job_title = job_part

            if og_desc_m:
                desc = og_desc_m.group(1)
                # " 1,234 connections | Software Engineer at Google | San Francisco Bay Area"
                conn_m = re.search(r'([\d,]+)\s+connections?', desc, re.I)
                loc_m = re.search(r'\|\s*([A-Za-z][\w\s,]{3,50})\s*$', desc)
                connections = conn_m.group(1) if conn_m else ""
                if loc_m:
                    location = loc_m.group(1).strip()

            if profile_name:
                findings.append(Finding(
                    kind="identity", source="linkedin_intel",
                    title="LinkedIn: " + profile_name
                          + (" — " + job_title if job_title else "")
                          + (" @ " + company if company else "")
                          + (" [" + location + "]" if location else ""),
                    url="https://www.linkedin.com/in/" + slug,
                    snippet="LinkedIn: name=" + profile_name + " title=" + job_title
                            + " company=" + company + " location=" + location
                            + " connections=" + connections,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "linkedin"},
                ))
                if profile_name.lower() not in (slug.lower(), slug.lower().replace("-", " ")):
                    findings.append(Finding(
                        kind="identity", source="linkedin_intel",
                        title="LinkedIn name: " + profile_name,
                        url="https://www.linkedin.com/in/" + slug,
                        snippet="LinkedIn og:title name=" + profile_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": profile_name},
                    ))
                if company:
                    findings.append(Finding(
                        kind="identity", source="linkedin_intel",
                        title="LinkedIn employer: " + company
                              + (" — " + job_title if job_title else ""),
                        url="https://www.linkedin.com/in/" + slug,
                        snippet="LinkedIn employer=" + company + " title=" + job_title,
                        evidence="profile_page", tier=1,
                        data={"class": "employer", "value": company},
                    ))
                if location:
                    findings.append(Finding(
                        kind="identity", source="linkedin_intel",
                        title="LinkedIn location: " + location,
                        url="https://www.linkedin.com/in/" + slug,
                        snippet="LinkedIn location=" + location,
                        evidence="profile_page", tier=1,
                        data={"class": "geo", "value": location},
                    ))

            # Skills/education from JSON-LD
            if jsonld_m:
                jsonld = jsonld_m.group(1)
                edu_m = re.search(r'"alumniOf"\s*:\s*\[?"([^"]{3,80})"', jsonld)
                skills_m = re.findall(r'"hasOccupation"\s*:\s*\[?"([^"]{3,60})"', jsonld)
                if edu_m:
                    findings.append(Finding(
                        kind="identity", source="linkedin_intel",
                        title="LinkedIn education: " + edu_m.group(1),
                        url="https://www.linkedin.com/in/" + slug,
                        snippet="LinkedIn alumniOf=" + edu_m.group(1),
                        evidence="profile_page", tier=1,
                        data={"class": "education", "value": edu_m.group(1)},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="linkedin_intel: no data for: " + seed)
    return ModuleResult(findings=findings)
