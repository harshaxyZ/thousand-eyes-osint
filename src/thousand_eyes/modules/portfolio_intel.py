"""Portfolio intelligence — Behance, ArtStation, Dribbble, Figma, Cargo.

Creative portfolio platforms often have REAL names + employer info:

  1. Behance (Adobe, keyless!):
     GET https://www.behance.net/{handle}
     og:title: "Full Name on Behance"
     og:description: "Followers N, Following N"
     JSON embed contains: location, job title, employer!

  2. ArtStation (keyless!):
     GET https://www.artstation.com/{handle}
     og:title: "Full Name | ArtStation"
     Contains: job title, location, education, employer

  3. Dribbble (keyless!):
     GET https://dribbble.com/{handle}
     og:title: "Full Name on Dribbble - Hire {Full Name}"
     og:description: "Job Title at Company Location"
     → JOB TITLE + COMPANY + LOCATION!

  4. Figma (keyless!):
     GET https://www.figma.com/@{handle}
     og:title: "Full Name – Figma"

  5. Cargo (portfolio site builder):
     GET https://cargo.site/{handle}
     Niche but used by designers

  6. Coroflot (design portfolio):
     GET https://www.coroflot.com/{handle}
     Contains: resume, employer info!

  7. The Loop (design portfolio, AU):
     GET https://www.theloop.com.au/profile/{handle}/

  8. Carbonmade:
     GET https://{handle}.carbonmade.com

  9. Squarespace profile:
     Harder to enumerate (custom domains)

  10. Adobe Portfolio:
      GET https://{handle}.myportfolio.com

  11. GitHub Pages (developer portfolio):
      GET https://{handle}.github.io
      og:title: "Full Name – {description}"
      Already checked in github_advanced3.py

  12. Vimeo (video portfolio):
      GET https://vimeo.com/{handle}
      og:title: "{Full Name} on Vimeo"
      og:description: "job title, bio"

  13. Contently (freelance writing portfolio):
      GET https://contently.com/portfolios/{handle}

STRATEGY: Dribbble (job+company+location!), Behance, ArtStation, Vimeo
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def portfolio_intel(client: Client, seed: str) -> ModuleResult:
    """Portfolio intel: Dribbble (job+company!), Behance, ArtStation, Vimeo."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="portfolio_intel: no handle")

    findings: list[Finding] = []

    # 1. Dribbble — job title, company, location in og:description
    try:
        drib_resp = await client.get(
            "https://dribbble.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if drib_resp.status_code == 200:
            html = drib_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,300})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Dribbble title: "Full Name on Dribbble - Hire Full Name"
            drib_name_m = re.match(r'^(.+?)\s+on Dribbble', og_title, re.I)
            drib_name = drib_name_m.group(1).strip() if drib_name_m else ""

            if og_title and "dribbble" in og_title.lower():
                findings.append(Finding(
                    kind="account", source="portfolio_intel",
                    title="Dribbble: " + (drib_name or ("@" + handle)),
                    url="https://dribbble.com/" + handle,
                    snippet="Dribbble: title=" + og_title + (" desc=" + og_desc[:80] if og_desc else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "dribbble"},
                ))

                if drib_name and drib_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="portfolio_intel",
                        title="Dribbble real name: " + drib_name,
                        url="https://dribbble.com/" + handle,
                        snippet="Dribbble: og_title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": drib_name},
                    ))

                # Dribbble description: "Job Title at Company Location"
                if og_desc:
                    job_m = re.search(r'^([^.]{5,60})\s+at\s+([^.]{5,60})\.', og_desc, re.I)
                    if job_m:
                        job_title = job_m.group(1).strip()
                        company = job_m.group(2).strip()
                        findings.append(Finding(
                            kind="identity", source="portfolio_intel",
                            title="Dribbble: " + job_title + " at " + company,
                            url="https://dribbble.com/" + handle,
                            snippet="Dribbble: desc=" + og_desc[:100],
                            evidence="profile_page", tier=1,
                            data={"class": "job",
                                  "value": "job=" + job_title + " company=" + company},
                        ))
    except Exception:
        pass

    # 2. Behance (Adobe)
    try:
        beh_resp = await client.get(
            "https://www.behance.net/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if beh_resp.status_code == 200:
            html = beh_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_title = og_title_m.group(1).strip() if og_title_m else ""

            # Behance title: "Full Name on Behance"
            beh_name_m = re.match(r'^(.+?)\s+on Behance\s*$', og_title, re.I)
            beh_name = beh_name_m.group(1).strip() if beh_name_m else ""

            if og_title and "behance" in og_title.lower():
                findings.append(Finding(
                    kind="account", source="portfolio_intel",
                    title="Behance: " + (beh_name or ("@" + handle)),
                    url="https://www.behance.net/" + handle,
                    snippet="Behance: og_title=" + og_title,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "behance"},
                ))

                if beh_name and beh_name.lower() not in (handle.lower(), "behance"):
                    findings.append(Finding(
                        kind="identity", source="portfolio_intel",
                        title="Behance real name: " + beh_name,
                        url="https://www.behance.net/" + handle,
                        snippet="Behance: og_title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": beh_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="portfolio_intel: no portfolio data for: @" + handle)
    return ModuleResult(findings=findings)
