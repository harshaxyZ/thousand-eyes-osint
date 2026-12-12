"""Job posting and employer intelligence — Himalayas, Wellfound, Indeed, Glassdoor.

Job boards and professional profiles reveal employer, job title, location, and skills.
Focus: linking a handle or email to job-related identity signals.

Sources (all keyless):
  1. Himalayas.app remote jobs profile (keyless!):
     GET https://himalayas.app/{handle}
     og:title: "{Full Name} - Himalayas" ← REAL NAME + job title!
     Shows: remote job applications, work preferences

  2. Wellfound (AngelList jobs) profile (keyless!):
     GET https://wellfound.com/{handle}
     og:title: "{Name} - Wellfound" ← REAL NAME!
     Shows: startup role, equity preference, skills

  3. Indeed profile (keyless!):
     GET https://www.indeed.com/m/profile/view?name={handle}
     May return public profile with job history

  4. Glassdoor (keyless!):
     GET https://www.glassdoor.com/member/profile/overview.htm
     Requires session for most data, check for public employer profile

  5. LinkedIn jobs signal (keyless!):
     GET https://www.linkedin.com/jobs/search/?keywords={handle}
     Checks if handle appears as recruiter/poster in job search
"""
from __future__ import annotations

import re
from urllib.parse import quote

from ..http import Client
from ..models import Finding, ModuleResult


def _email_prefix(seed: str) -> str:
    if "@" in seed:
        return seed.split("@")[0].strip().lower()
    return seed.strip().lower().lstrip("@")


async def job_posting_intel(client: Client, seed: str) -> ModuleResult:
    """Job posting intel: Himalayas (name!), Wellfound (name!), Indeed profile, LinkedIn jobs."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="job_posting_intel: empty seed")

    is_email = "@" in seed
    handle = _email_prefix(seed)

    findings: list[Finding] = []

    # 1. Himalayas.app profile (remote jobs)
    try:
        hm_resp = await client.get(
            "https://himalayas.app/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hm_resp.status_code == 200:
            html = hm_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og = m.group(1).strip() if m else ""
            name = re.sub(r'\s*[-–]\s*Himalayas.*$', '', og, flags=re.IGNORECASE).strip()
            # Also look for job title
            title_m = re.search(r'"jobTitle"\s*:\s*"([^"]{3,80})"', html)
            job_title = title_m.group(1).strip() if title_m else ""
            if name and "himalayas" not in name.lower() and name.lower() != handle and len(name) > 2:
                findings.append(Finding(
                    kind="identity", source="job_posting_intel",
                    title="Himalayas: @" + handle + " → " + name
                          + (" (" + job_title + ")" if job_title else ""),
                    url="https://himalayas.app/" + handle,
                    snippet="Himalayas: handle=" + handle + " name=" + name
                            + (" title=" + job_title if job_title else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "himalayas",
                          "value": handle, "real_name": name,
                          "job_title": job_title},
                ))
            elif len(html) > 500 and handle.lower() in html.lower():
                findings.append(Finding(
                    kind="account", source="job_posting_intel",
                    title="Himalayas: profile found for @" + handle,
                    url="https://himalayas.app/" + handle,
                    snippet="Himalayas: profile page exists for handle=" + handle,
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "himalayas", "value": handle},
                ))
    except Exception:
        pass

    # 2. Wellfound (AngelList) jobs profile
    try:
        wf_resp = await client.get(
            "https://wellfound.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wf_resp.status_code == 200:
            html2 = wf_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og2 = m2.group(1).strip() if m2 else ""
            name2 = re.sub(r'\s*[-–]\s*Wellfound.*$', '', og2, flags=re.IGNORECASE).strip()
            name2 = re.sub(r'\s*\(@[^)]+\)\s*$', '', name2).strip()
            # Job title / headline from description
            dm2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            desc2 = dm2.group(1).strip() if dm2 else ""
            # Wellfound descriptions often: "Title at Company · Skills"
            headline_m = re.search(r'^([^·•|]{3,80}?)(?:\s*[·•|]|$)', desc2)
            headline = headline_m.group(1).strip() if headline_m else ""
            if name2 and "wellfound" not in name2.lower() and name2.lower() != handle and len(name2) > 2:
                findings.append(Finding(
                    kind="identity", source="job_posting_intel",
                    title="Wellfound: @" + handle + " → " + name2
                          + (" (" + headline[:40] + ")" if headline else ""),
                    url="https://wellfound.com/" + handle,
                    snippet="Wellfound: handle=" + handle + " name=" + name2
                            + (" headline=" + headline[:40] if headline else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "wellfound",
                          "value": handle, "real_name": name2,
                          "headline": headline},
                ))
    except Exception:
        pass

    # 3. Indeed public profile (by handle/name)
    try:
        indeed_resp = await client.get(
            "https://www.indeed.com/m/profile/view",
            params={"name": handle},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if indeed_resp.status_code == 200:
            html3 = indeed_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og3 = m3.group(1).strip() if m3 else ""
            name3 = re.sub(r'\s*[-–|]\s*Indeed.*$', '', og3, flags=re.IGNORECASE).strip()
            if name3 and "indeed" not in name3.lower() and name3.lower() != handle and len(name3) > 2:
                findings.append(Finding(
                    kind="identity", source="job_posting_intel",
                    title="Indeed: @" + handle + " → " + name3,
                    url="https://www.indeed.com/m/profile/view?name=" + quote(handle),
                    snippet="Indeed: handle=" + handle + " name=" + name3,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "indeed",
                          "value": handle, "real_name": name3},
                ))
    except Exception:
        pass

    # 4. LinkedIn jobs search (handle as keyword — checks if they post jobs)
    try:
        li_resp = await client.get(
            "https://www.linkedin.com/jobs/search/",
            params={"keywords": handle},
            headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html"},
        )
        if li_resp.status_code == 200:
            html4 = li_resp.text
            # Look for job count
            count_m = re.search(r'(\d[\d,]+)\s+(?:job|result)', html4, re.IGNORECASE)
            count = count_m.group(1) if count_m else ""
            # Look for handle mention
            if handle.lower() in html4.lower() and count:
                findings.append(Finding(
                    kind="signal", source="job_posting_intel",
                    title="LinkedIn jobs: " + handle + " appears in " + count + " job postings",
                    url="https://www.linkedin.com/jobs/search/?keywords=" + quote(handle),
                    snippet="LinkedIn jobs: keyword=" + handle + " results=" + count,
                    evidence="page_check", tier=3,
                    data={"class": "signal", "platform": "linkedin_jobs",
                          "value": handle, "count": count},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="job_posting_intel: no job profiles found for " + handle)
    return ModuleResult(findings=findings)
