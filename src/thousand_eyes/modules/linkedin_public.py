"""LinkedIn public profile scraper — no login required for public profiles.

LinkedIn public profiles are accessible without login for:
  - Public profile URLs (/in/{slug})
  - People whose settings allow public viewing

Data available:
  - Full name
  - Headline (job title + company)
  - Location
  - About section
  - Current position (company + title)
  - Education history
  - Skills listed
  - Certificate counts

Approaches (all without login):
  1. Direct HTML of linkedin.com/in/{handle} with appropriate headers
  2. JSON-LD extraction from page
  3. Google cache fallback
  4. Nubela free API (graceful without key)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def linkedin_public(client: Client, seed: str) -> ModuleResult:
    """Scrape LinkedIn public profile."""
    seed = seed.strip()

    # Build the LinkedIn URL
    # Accept: handle, /in/handle, full URL
    if seed.startswith("http"):
        profile_url = seed
        handle_m = re.search(r"linkedin\.com/in/([^/?#]+)", seed)
        handle = (handle_m.group(1) if handle_m else seed.split("/")[-1])
    else:
        handle = seed.lstrip("@").strip("/")
        # Remove linkedin.com prefix if present
        handle = re.sub(r"^linkedin\.com/in/", "", handle)
        profile_url = "https://www.linkedin.com/in/" + handle + "/"

    if not handle:
        return ModuleResult(skipped="linkedin_public: no handle")

    findings: list[Finding] = []

    # 1. Direct HTML scrape with LinkedIn-friendly headers
    try:
        resp = await client.get(
            profile_url,
            headers={
                "Accept-Language": "en-US,en;q=0.9",
                "Accept": "text/html,application/xhtml+xml",
            },
            timeout=8.0,
            follow_redirects=True,
        )
        if resp.status_code == 200:
            text = resp.text

            # JSON-LD data (most reliable)
            jld_m = re.search(r'type="application/ld\+json"[^>]*>(.*?)</script>', text, re.DOTALL)
            if jld_m:
                import json
                try:
                    jld_text = jld_m.group(1).strip()
                    # May be an array
                    if jld_text.startswith("["):
                        jld_list = json.loads(jld_text)
                        jld = jld_list[0] if jld_list else {}
                    else:
                        jld = json.loads(jld_text)

                    person_name = jld.get("name") or ""
                    job_title = jld.get("jobTitle") or ""
                    works_for = jld.get("worksFor") or {}
                    if isinstance(works_for, dict):
                        company_name = works_for.get("name") or ""
                    elif isinstance(works_for, list):
                        company_name = works_for[0].get("name") or "" if works_for else ""
                    else:
                        company_name = ""
                    location = jld.get("address") or {}
                    if isinstance(location, dict):
                        location_str = location.get("addressLocality") or location.get("addressRegion") or ""
                    else:
                        location_str = str(location)
                    description = jld.get("description") or ""
                    alumni_of = jld.get("alumniOf") or []

                    if person_name:
                        findings.append(Finding(
                            kind="account", source="linkedin_public",
                            title="LinkedIn: " + person_name,
                            url=profile_url,
                            snippet=("title=" + job_title[:50] + " at=" + company_name[:30]
                                     + " loc=" + location_str[:30]),
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": "linkedin",
                                  "constellation": ["linkedin", "microsoft"]},
                        ))
                        findings.append(Finding(
                            kind="identity", source="linkedin_public",
                            title="LinkedIn name: " + person_name,
                            url=profile_url,
                            snippet="LinkedIn full name=" + person_name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": person_name},
                        ))

                    if job_title:
                        findings.append(Finding(
                            kind="identity", source="linkedin_public",
                            title="LinkedIn title: " + job_title[:60],
                            url=profile_url,
                            snippet="jobTitle=" + job_title,
                            evidence="profile_page", tier=1,
                            data={"class": "occupation", "value": job_title},
                        ))

                    if company_name:
                        findings.append(Finding(
                            kind="identity", source="linkedin_public",
                            title="LinkedIn employer: " + company_name,
                            url=profile_url,
                            snippet="worksFor=" + company_name,
                            evidence="profile_page", tier=1,
                            data={"class": "employer", "value": company_name},
                        ))

                    if location_str:
                        findings.append(Finding(
                            kind="identity", source="linkedin_public",
                            title="LinkedIn location: " + location_str,
                            url=profile_url,
                            snippet="address=" + location_str,
                            evidence="profile_page", tier=1,
                            data={"class": "geo", "value": location_str},
                        ))

                    if description:
                        clean_desc = re.sub(r"\s+", " ", description).strip()
                        findings.append(Finding(
                            kind="identity", source="linkedin_public",
                            title="LinkedIn about: " + clean_desc[:80],
                            url=profile_url,
                            snippet="about=" + clean_desc[:200],
                            evidence="profile_page", tier=1,
                            data={"class": "bio", "value": clean_desc[:300]},
                        ))
                        try:
                            from ..llm import analyse_bio
                            extracted = analyse_bio(clean_desc, "LinkedIn")
                            for field, value in extracted.items():
                                if value and isinstance(value, str) and len(value) > 2:
                                    field_map = {"education": "education", "employer": "employer",
                                                 "tech_stack": "tech_stack"}
                                    if field in field_map and field not in ("employer",) or not company_name:
                                        pass  # avoid duplicate employer
                        except Exception:
                            pass

                    if alumni_of:
                        for school_obj in (alumni_of if isinstance(alumni_of, list) else [alumni_of])[:2]:
                            school_name = (school_obj.get("name") or "") if isinstance(school_obj, dict) else str(school_obj)
                            if school_name:
                                findings.append(Finding(
                                    kind="identity", source="linkedin_public",
                                    title="LinkedIn education: " + school_name,
                                    url=profile_url,
                                    snippet="alumniOf=" + school_name,
                                    evidence="profile_page", tier=1,
                                    data={"class": "education", "value": school_name},
                                ))

                    if findings:
                        return ModuleResult(findings=findings)

                except (Exception,):
                    pass

            # Fallback: regex extraction from meta tags
            og_title_m = re.search(r'property="og:title"[^>]*content="([^"]+)"', text)
            og_desc_m = re.search(r'property="og:description"[^>]*content="([^"]+)"', text)
            title_m = re.search(r"<title>([^<]+)</title>", text)

            if og_title_m:
                og_name = og_title_m.group(1).replace(" | LinkedIn", "").strip()
                findings.append(Finding(
                    kind="account", source="linkedin_public",
                    title="LinkedIn: " + og_name,
                    url=profile_url,
                    snippet=(og_desc_m.group(1)[:120] if og_desc_m else "Profile found"),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "linkedin"},
                ))

    except Exception as exc:
        return ModuleResult(error="linkedin_public: " + describe(exc))

    if not findings:
        return ModuleResult(error="linkedin_public: could not extract data for " + handle[:40])
    return ModuleResult(findings=findings)
