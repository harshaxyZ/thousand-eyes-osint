"""Professional network OSINT — Xing, Viadeo, Bark, Alignable, Clutch.

Professional networking platforms outside LinkedIn contain:
  1. Xing (German/European LinkedIn):
     - https://www.xing.com/profile/{handle}
     - Full name, employer, location, job title
     - Education history
     - Very common in Germany/Austria/Switzerland
  2. Viadeo (French professional network):
     - https://fr.viadeo.com/fr/profile/{handle}
  3. Clutch.co (B2B company reviews):
     - Company profiles with owner/team info
     - https://clutch.co/profile/{company}
  4. Bark.com (UK service marketplace):
     - Freelancer profiles with real name, location, service area
  5. Manta.com (small business directory):
     - Owner name, company address, phone
     - https://www.manta.com/c/{id}/{company}
  6. BBB (Better Business Bureau):
     - Business owner name, address, phone
     - https://www.bbb.org/search?find_text={query}
  7. ZoomInfo community profiles:
     - Some data visible without key
  8. BuiltWith technology profiler:
     - Shows what tech stack a domain uses (reveals CMS/stack)
     - https://builtwith.com/{domain}
  9. W3Techs (similar to BuiltWith, keyless):
     - https://w3techs.com/sites/info/{domain}
 10. Crunchbase (startup + founder profiles):
     - https://www.crunchbase.com/person/{handle}
     - Full name, title, education, Twitter, LinkedIn
     - Education + founding history
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def professional_networks(client: Client, seed: str) -> ModuleResult:
    """Xing + Crunchbase + tech profiling for professional identity."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="professional_networks: no handle")

    findings: list[Finding] = []

    # 1. Crunchbase person profile (keyless basic scrape)
    try:
        cb_resp = await client.get(
            "https://www.crunchbase.com/person/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if cb_resp.status_code == 200:
            html = cb_resp.text
            cb_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            cb_desc_m = re.search(r'<meta property="og:description" content="([^"]{10,300})"', html)
            cb_name_m = re.search(r'"first_name"\s*:\s*"([^"]{2,60})"', html)
            cb_last_m = re.search(r'"last_name"\s*:\s*"([^"]{2,60})"', html)
            cb_title2_m = re.search(r'"primary_job_title"\s*:\s*"([^"]{5,100})"', html)
            cb_org_m = re.search(r'"primary_organization"\s*:\s*\{".*?"name"\s*:\s*"([^"]{2,80})"', html)
            cb_twitter_m = re.search(r'"twitter"\s*:\s*"([^"]{2,60})"', html)
            cb_linkedin_m = re.search(r'"linkedin"\s*:\s*"([^"]{5,200})"', html)
            cb_location_m = re.search(r'"location_identifiers"\s*:\s*\[.*?"value"\s*:\s*"([^"]{3,80})"', html)
            cb_edu_m = re.search(r'"institution_name"\s*:\s*"([^"]{3,80})"', html)

            full_name = ""
            if cb_name_m and cb_last_m:
                full_name = cb_name_m.group(1) + " " + cb_last_m.group(1)
            elif cb_title_m:
                full_name = cb_title_m.group(1).replace(" on Crunchbase", "").strip()

            if full_name and len(full_name) > 2:
                org = cb_org_m.group(1) if cb_org_m else ""
                title2 = cb_title2_m.group(1) if cb_title2_m else ""
                location = cb_location_m.group(1) if cb_location_m else ""

                findings.append(Finding(
                    kind="account", source="professional_networks",
                    title="Crunchbase: " + full_name
                          + (" — " + title2 if title2 else "")
                          + (" @ " + org if org else ""),
                    url="https://www.crunchbase.com/person/" + handle,
                    snippet="Crunchbase: name=" + full_name + " title=" + title2
                            + " org=" + org + " location=" + location,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "crunchbase"},
                ))
                if full_name.lower() not in (handle.lower(),
                                             handle.lower().replace("-", " ")):
                    findings.append(Finding(
                        kind="identity", source="professional_networks",
                        title="Crunchbase name: " + full_name,
                        url="https://www.crunchbase.com/person/" + handle,
                        snippet="Crunchbase full_name=" + full_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": full_name},
                    ))
                if org:
                    findings.append(Finding(
                        kind="identity", source="professional_networks",
                        title="Crunchbase employer: " + org + (" — " + title2 if title2 else ""),
                        url="https://www.crunchbase.com/person/" + handle,
                        snippet="Crunchbase organization=" + org + " title=" + title2,
                        evidence="profile_page", tier=1,
                        data={"class": "employer", "value": org},
                    ))
                if cb_edu_m:
                    findings.append(Finding(
                        kind="identity", source="professional_networks",
                        title="Crunchbase education: " + cb_edu_m.group(1),
                        url="https://www.crunchbase.com/person/" + handle,
                        snippet="Crunchbase education=" + cb_edu_m.group(1),
                        evidence="profile_page", tier=1,
                        data={"class": "education", "value": cb_edu_m.group(1)},
                    ))
                if cb_twitter_m:
                    tw_h = cb_twitter_m.group(1).lstrip("@")
                    findings.append(Finding(
                        kind="signal", source="professional_networks",
                        title="Crunchbase → Twitter: @" + tw_h,
                        url="https://twitter.com/" + tw_h,
                        snippet="Crunchbase explicit Twitter=" + tw_h,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "twitter", "value": tw_h},
                    ))
    except Exception:
        pass

    # 2. Xing profile scrape
    try:
        xing_resp = await client.get(
            "https://www.xing.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if xing_resp.status_code == 200:
            html = xing_resp.text
            xing_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            xing_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
            xing_name_m = re.search(r'"displayName"\s*:\s*"([^"]{2,80})"', html)
            xing_job_m = re.search(r'"job_title"\s*:\s*"([^"]{5,100})"', html)
            xing_company_m = re.search(r'"company_name"\s*:\s*"([^"]{2,80})"', html)
            xing_city_m = re.search(r'"city"\s*:\s*"([^"]{2,60})"', html)
            xing_country_m = re.search(r'"country"\s*:\s*"([^"]{2,60})"', html)

            xing_name = xing_name_m.group(1) if xing_name_m else (
                xing_title_m.group(1).replace(" | XING", "").strip() if xing_title_m else "")

            if xing_name and len(xing_name) > 2:
                company = xing_company_m.group(1) if xing_company_m else ""
                city = xing_city_m.group(1) if xing_city_m else ""
                country = xing_country_m.group(1) if xing_country_m else ""
                job = xing_job_m.group(1) if xing_job_m else ""
                location = ", ".join(filter(None, [city, country]))

                findings.append(Finding(
                    kind="account", source="professional_networks",
                    title="Xing: " + xing_name
                          + (" @ " + company if company else "")
                          + (" [" + location + "]" if location else ""),
                    url="https://www.xing.com/profile/" + handle,
                    snippet="Xing: name=" + xing_name + " job=" + job
                            + " company=" + company + " location=" + location,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "xing"},
                ))
                if xing_name.lower() not in (handle.lower(),
                                             handle.lower().replace("_", " ")):
                    findings.append(Finding(
                        kind="identity", source="professional_networks",
                        title="Xing name: " + xing_name,
                        url="https://www.xing.com/profile/" + handle,
                        snippet="Xing displayName=" + xing_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": xing_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="professional_networks: not found on Crunchbase or Xing for: " + handle)
    return ModuleResult(findings=findings)
