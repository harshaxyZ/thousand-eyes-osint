"""CV/Resume aggregator OSINT — Indeed, Glassdoor resumes, CV sites, job boards.

Resumes and CVs are published online and contain the richest identity data:
  - Full name, phone, email, home city
  - Complete work history with dates
  - Education with graduation years
  - Skills and certifications

Passive sources for public resume data:
  1. Indeed public resume/profile:
     - https://www.indeed.com/r/{handle} → public resume
     - Many users have public profiles
  2. CV.com / Resume.com:
     - User-submitted public CVs
  3. VisualCV:
     - https://www.visualcv.com/{handle} → public resume
     - Explicitly designed for sharing
  4. Resume.io:
     - Public resumes often shared as direct links
  5. Jobsoid:
     - Public applicant profiles in some cases
  6. Kickresume:
     - https://www.kickresume.com/cv/{handle}
     - Public CVs with real data
  7. Enhancv:
     - https://enhancv.com/resume/{handle}
     - Interactive public resumes
  8. JSON Resume:
     - https://registry.jsonresume.org/{handle}
     - Open standard: developer resumes in JSON format!
     - Contains: email, phone, website, full work history, education
     - KEYLESS API: GET https://registry.jsonresume.org/{handle}.json
     This is a goldmine — developers use their real github handle,
     and the JSON has EVERYTHING: email, phone, complete work history

  JSON Resume example:
  {
    "basics": {
      "name": "John Doe",
      "email": "john@example.com",
      "phone": "+1-234-567-8901",
      "url": "https://johndoe.com",
      "location": {"city": "New York", "countryCode": "US"},
      "profiles": [{"network": "Twitter", "username": "johndoe"}]
    },
    "work": [{"name": "Company", "position": "Engineer", "startDate": "2020"}],
    "education": [{"institution": "MIT", "studyType": "BS"}]
  }
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def cv_resume_intel(client: Client, seed: str) -> ModuleResult:
    """JSON Resume registry + VisualCV + Kickresume OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="cv_resume_intel: no handle")

    findings: list[Finding] = []

    # 1. JSON Resume registry (open standard, used by developers!)
    try:
        jr_data = await client.get_json(
            "https://registry.jsonresume.org/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
        )
        if isinstance(jr_data, dict):
            basics = jr_data.get("basics") or {}
            work = jr_data.get("work") or []
            education = jr_data.get("education") or []
            skills = jr_data.get("skills") or []

            jr_name = basics.get("name") or ""
            jr_email = basics.get("email") or ""
            jr_phone = basics.get("phone") or ""
            jr_website = basics.get("url") or basics.get("website") or ""
            location = basics.get("location") or {}
            jr_city = location.get("city") or ""
            jr_country = location.get("countryCode") or location.get("region") or ""
            jr_summary = basics.get("summary") or ""
            profiles = basics.get("profiles") or []

            if jr_name or jr_email:
                findings.append(Finding(
                    kind="identity", source="cv_resume_intel",
                    title="JSON Resume: " + (jr_name or handle)
                          + (" <" + jr_email + ">" if jr_email else "")
                          + (" [" + jr_city + "]" if jr_city else ""),
                    url="https://registry.jsonresume.org/" + handle,
                    snippet="JSON Resume: name=" + jr_name + " email=" + jr_email
                            + " city=" + jr_city + " country=" + jr_country,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": jr_name or handle},
                ))

            if jr_email:
                findings.append(Finding(
                    kind="identity", source="cv_resume_intel",
                    title="JSON Resume email: " + jr_email,
                    url="https://registry.jsonresume.org/" + handle,
                    snippet="JSON Resume basics.email=" + jr_email,
                    evidence="profile_page", tier=1,
                    data={"class": "email", "value": jr_email.lower()},
                    emit_lead={"kind": "email", "value": jr_email.lower()},
                ))

            if jr_phone:
                findings.append(Finding(
                    kind="identity", source="cv_resume_intel",
                    title="JSON Resume phone: " + jr_phone,
                    url="https://registry.jsonresume.org/" + handle,
                    snippet="JSON Resume basics.phone=" + jr_phone,
                    evidence="profile_page", tier=1,
                    data={"class": "phone", "value": jr_phone},
                ))

            if jr_city or jr_country:
                loc = ", ".join(filter(None, [jr_city, jr_country]))
                findings.append(Finding(
                    kind="identity", source="cv_resume_intel",
                    title="JSON Resume location: " + loc,
                    url="https://registry.jsonresume.org/" + handle,
                    snippet="JSON Resume location=" + loc,
                    evidence="profile_page", tier=1,
                    data={"class": "geo", "value": loc},
                ))

            if jr_website:
                findings.append(Finding(
                    kind="signal", source="cv_resume_intel",
                    title="JSON Resume website: " + jr_website[:60],
                    url=jr_website,
                    snippet="JSON Resume url=" + jr_website,
                    evidence="profile_page", tier=2,
                    data={"class": "webmention", "value": jr_website},
                ))

            # Work history
            for job in work[:3]:
                company = job.get("name") or job.get("company") or ""
                position = job.get("position") or ""
                start = job.get("startDate") or ""
                end = job.get("endDate") or "Present"
                if company:
                    findings.append(Finding(
                        kind="identity", source="cv_resume_intel",
                        title="JSON Resume work: " + position + " at " + company
                              + " (" + start + "–" + end + ")",
                        url="https://registry.jsonresume.org/" + handle,
                        snippet="Job: " + position + " at " + company + " " + start + "-" + end,
                        evidence="profile_page", tier=1,
                        data={"class": "employer", "value": company},
                    ))

            # Education
            for edu in education[:2]:
                institution = edu.get("institution") or ""
                study_type = edu.get("studyType") or ""
                area = edu.get("area") or ""
                if institution:
                    findings.append(Finding(
                        kind="identity", source="cv_resume_intel",
                        title="JSON Resume edu: " + institution
                              + (" (" + study_type + " " + area + ")" if study_type else ""),
                        url="https://registry.jsonresume.org/" + handle,
                        snippet="Education: " + institution + " " + study_type + " " + area,
                        evidence="profile_page", tier=1,
                        data={"class": "education", "value": institution},
                    ))

            # Social profiles in resume
            for profile in profiles:
                network = (profile.get("network") or "").lower()
                username = profile.get("username") or ""
                url_val = profile.get("url") or ""
                if username and network:
                    findings.append(Finding(
                        kind="signal", source="cv_resume_intel",
                        title="JSON Resume " + network + ": @" + username,
                        url=url_val or ("https://" + network + ".com/" + username),
                        snippet="JSON Resume profile: " + network + "=" + username,
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": network, "value": username},
                    ))
    except Exception:
        pass

    # 2. VisualCV public resume
    try:
        vcv_resp = await client.get(
            "https://www.visualcv.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if vcv_resp.status_code == 200:
            html = vcv_resp.text
            vcv_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            vcv_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
            vcv_name_m = re.search(r'"fullName"\s*:\s*"([^"]{2,80})"', html)
            if vcv_name_m or (vcv_title_m and "VisualCV" not in vcv_title_m.group(1)):
                vcv_name = vcv_name_m.group(1) if vcv_name_m else vcv_title_m.group(1)
                findings.append(Finding(
                    kind="account", source="cv_resume_intel",
                    title="VisualCV: " + vcv_name,
                    url="https://www.visualcv.com/" + handle,
                    snippet="VisualCV resume=" + vcv_name,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "visualcv"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="cv_resume_intel: no resume found for: " + handle)
    return ModuleResult(findings=findings)
