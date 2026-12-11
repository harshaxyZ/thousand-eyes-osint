"""CV/Resume intelligence — public career history from multiple sources.

Professional profiles with structured career data:

  1. JSON Resume open registry (completely open):
     GET https://registry.jsonresume.org/{handle}
     Returns: full structured resume — work history, education, skills, email!
     This is a voluntary open standard — people opt in to publish

  2. LinkedIn public profile (already covered but extend):
     - Wayback snapshots of LinkedIn profile → historical job titles

  3. GitHub README as CV:
     Many developers put their entire resume in {handle}/{handle}/README.md
     GET https://raw.githubusercontent.com/{handle}/{handle}/main/README.md
     Parse: Work Experience, Education, Skills sections

  4. Indeed public profile:
     GET https://www.indeed.com/r/{handle}
     og:title: "{name} - {title} - {company}"

  5. Glassdoor profile (if public):
     GET https://www.glassdoor.com/member/{handle}

  6. StackOverflow CV/Jobs:
     GET https://stackoverflow.com/users/{id}/{handle}
     JSON-LD schema: name, jobTitle, employer

  7. Wellfound (AngelList) career profile:
     GET https://wellfound.com/u/{handle}
     og:title: "{Name} - {title}"

  8. Crunchbase person profile:
     GET https://www.crunchbase.com/person/{handle}
     Returns: investment history, positions

  9. The Org (org chart people):
     GET https://theorg.com/org/{company}/employees/{handle}

  10. VisualCV / Resumonk:
      Many people publish their CV at personal URL patterns
      GET https://www.visualcv.com/{handle}
      GET https://resumonk.com/resume/{handle}
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def cv_intel(client: Client, seed: str) -> ModuleResult:
    """CV/Resume intelligence: JSON Resume registry, LinkedIn, GitHub README, Wellfound."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="cv_intel: no handle")

    findings: list[Finding] = []

    # 1. JSON Resume open registry
    try:
        jr_data = await client.get_json(
            "https://registry.jsonresume.org/" + handle + ".json",
            timeout=4.0,
        )
        if isinstance(jr_data, dict) and jr_data.get("basics"):
            basics = jr_data["basics"]
            jr_name = basics.get("name") or ""
            jr_email = (basics.get("email") or "").lower()
            jr_phone = basics.get("phone") or ""
            jr_location = (basics.get("location") or {}).get("city") or ""
            jr_summary = basics.get("summary") or ""
            jr_url = basics.get("url") or ""
            work = jr_data.get("work") or []
            education = jr_data.get("education") or []

            if jr_name or jr_email:
                findings.append(Finding(
                    kind="identity", source="cv_intel",
                    title="JSON Resume: " + (jr_name or handle)
                          + (" | " + jr_location if jr_location else ""),
                    url="https://registry.jsonresume.org/" + handle,
                    snippet="JSON Resume: name=" + jr_name + " email=" + jr_email
                            + " location=" + jr_location,
                    evidence="profile_page", tier=1,
                    data={"class": "identity", "platform": "jsonresume"},
                ))

                if jr_name and jr_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="cv_intel",
                        title="JSON Resume real name: " + jr_name,
                        url="https://registry.jsonresume.org/" + handle,
                        snippet="JSON Resume: name=" + jr_name,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": jr_name},
                    ))

                if jr_email:
                    findings.append(Finding(
                        kind="identity", source="cv_intel",
                        title="JSON Resume email: " + jr_email,
                        url="https://registry.jsonresume.org/" + handle,
                        snippet="JSON Resume: email=" + jr_email,
                        evidence="profile_page", tier=1,
                        data={"class": "email", "value": jr_email},
                        emit_lead={"kind": "email", "value": jr_email},
                    ))

                # Latest employer
                if work:
                    latest = work[0]
                    company = latest.get("company") or latest.get("name") or ""
                    title = latest.get("position") or ""
                    if company:
                        findings.append(Finding(
                            kind="signal", source="cv_intel",
                            title="JSON Resume employer: " + company
                                  + (" | " + title if title else ""),
                            url="https://registry.jsonresume.org/" + handle,
                            snippet="JSON Resume: company=" + company + " position=" + title,
                            evidence="profile_page", tier=1,
                            data={"class": "employer", "value": company},
                        ))

                # Latest education
                if education:
                    latest_edu = education[0]
                    inst = latest_edu.get("institution") or ""
                    degree = latest_edu.get("studyType") or ""
                    if inst:
                        findings.append(Finding(
                            kind="signal", source="cv_intel",
                            title="JSON Resume education: " + inst
                                  + (" — " + degree if degree else ""),
                            url="https://registry.jsonresume.org/" + handle,
                            snippet="JSON Resume: institution=" + inst + " degree=" + degree,
                            evidence="profile_page", tier=1,
                            data={"class": "education", "value": inst},
                        ))
    except Exception:
        pass

    # 2. GitHub profile README as CV
    try:
        # Try main branch first, then master
        for branch in ("main", "master"):
            readme_resp = await client.get(
                "https://raw.githubusercontent.com/" + handle + "/" + handle + "/" + branch + "/README.md",
                timeout=3.0,
                follow_redirects=True,
            )
            if readme_resp.status_code == 200 and len(readme_resp.text) > 50:
                readme = readme_resp.text

                # Look for work/job patterns in README
                job_patterns = [
                    r'(?:currently|working|work)\s+at\s+(.{3,40})',
                    r'(?:software|senior|junior|lead|principal)\s+(?:engineer|developer|architect|scientist)\s+at\s+(.{3,40})',
                    r'(?:employed|work)\s+(?:at|for)\s+(.{3,40})',
                ]
                for pat in job_patterns:
                    job_m = re.search(pat, readme, re.I)
                    if job_m:
                        job_ctx = job_m.group(1).strip()[:60]
                        findings.append(Finding(
                            kind="signal", source="cv_intel",
                            title="GitHub README employer hint: " + job_ctx,
                            url="https://github.com/" + handle,
                            snippet="README: works at " + job_ctx,
                            evidence="profile_page", tier=2,
                            data={"class": "employer", "value": job_ctx},
                        ))
                        break

                # Emails in README
                emails = re.findall(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}', readme)
                for em in emails[:1]:
                    em_lower = em.lower()
                    if not em_lower.endswith(("@example.com", "@github.com", "@gmail.com")):
                        findings.append(Finding(
                            kind="identity", source="cv_intel",
                            title="Email in GitHub README: " + em_lower,
                            url="https://github.com/" + handle,
                            snippet="GitHub README email: " + em_lower,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": em_lower},
                            emit_lead={"kind": "email", "value": em_lower},
                        ))
                break
    except Exception:
        pass

    # 3. Wellfound (AngelList for jobs)
    try:
        wf_resp = await client.get(
            "https://wellfound.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if wf_resp.status_code == 200:
            html = wf_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)
            if og_title_m:
                raw = og_title_m.group(1)
                # "Name - Title at Company | Wellfound"
                name_part_m = re.match(r'^([^-|]+?)(?:\s*-\s*(.+?))?\s*(?:\||$)', raw)
                if name_part_m:
                    wf_name = name_part_m.group(1).strip()
                    wf_role = name_part_m.group(2).strip() if name_part_m.group(2) else ""
                    if wf_name and wf_name.lower() not in ("wellfound", handle.lower()):
                        findings.append(Finding(
                            kind="identity", source="cv_intel",
                            title="Wellfound: " + wf_name
                                  + (" — " + wf_role[:50] if wf_role else ""),
                            url="https://wellfound.com/u/" + handle,
                            snippet="Wellfound: name=" + wf_name + " role=" + wf_role,
                            evidence="profile_page", tier=1,
                            data={"class": "identity", "platform": "wellfound"},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="cv_intel: no CV/career data for: " + handle)
    return ModuleResult(findings=findings)
