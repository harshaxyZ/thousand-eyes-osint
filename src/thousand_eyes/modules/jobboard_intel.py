"""Job board intelligence — professional profile discovery on hiring platforms.

Job boards and professional networks often have public profiles with real names,
work history, and contact info.

Sources:
  1. Indeed Profile (keyless!):
     GET https://my.indeed.com/p/{handle}
     og: tags with name, headline, location

  2. Wellfound (AngelList Talent):
     GET https://wellfound.com/u/{handle}
     og:title: "{Full Name} - {Job} | Wellfound"
     og:description: "Current company, location, skills"

  3. Toptal:
     GET https://www.toptal.com/resume/{handle}
     og:title: "{Full Name} - Toptal"

  4. Upwork:
     GET https://www.upwork.com/freelancers/{handle}
     og:title: "{Full Name} | Upwork"

  5. Fiverr:
     GET https://www.fiverr.com/{handle}
     og:title: "{handle} | Fiverr"
     og:description: "... {full name}"

  6. 99designs (Dribbble-ish for design):
     Not useful

  7. Lemon.io / Gun.io / Hired (require auth)

  8. GitHub Jobs (defunct) — skip

  9. HackerNews "Who's Hiring" — HN user mentions job search
     Already somewhat covered in crunchbase_intel.py

  10. Contra (keyless!):
      GET https://contra.com/@{handle}
      Profile page: og:title has real name + role

  11. Braintrust:
      GET https://app.usebraintrust.com/talent/{handle}

  12. Malt (freelance, Europe):
      GET https://www.malt.com/profile/{handle}
      og:title: "{Full Name} - {Job} | Malt"

STRATEGY: Wellfound (AngelList) og:title (name + job!), Malt profile, Contra
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def jobboard_intel(client: Client, seed: str) -> ModuleResult:
    """Job board intel: Wellfound (name + job!), Malt freelance profile, Contra."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="jobboard_intel: no handle")

    findings: list[Finding] = []

    # 1. Wellfound (AngelList Talent) profile
    try:
        resp = await client.get(
            "https://wellfound.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "Wellfound" in og_title:
                # Format: "Full Name - Job Title | Wellfound"
                profile = og_title.replace("| Wellfound", "").strip()
                parts = profile.split(" - ", 1)
                full_name = parts[0].strip()
                job_title = parts[1].strip() if len(parts) > 1 else ""

                if full_name and full_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="jobboard_intel",
                        title="Wellfound: " + full_name + (" — " + job_title[:40] if job_title else ""),
                        url="https://wellfound.com/u/" + handle,
                        snippet="Wellfound: name=" + full_name
                                + (" job=" + job_title[:50] if job_title else "")
                                + (" desc=" + og_desc[:50] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "wellfound",
                              "value": handle,
                              "real_name": full_name,
                              "job_title": job_title},
                    ))

                    # Emit real name as lead
                    if len(full_name.split()) >= 2:
                        findings.append(Finding(
                            kind="identity", source="jobboard_intel",
                            title="Wellfound real name: " + full_name,
                            url="https://wellfound.com/u/" + handle,
                            snippet="Wellfound: og_title real name=" + full_name,
                            evidence="page_check", tier=1,
                            data={"class": "identity", "value": "real_name=" + full_name},
                            emit_lead={"kind": "name", "value": full_name},
                        ))
    except Exception:
        pass

    # 2. Malt freelance profile (Europe-focused)
    try:
        malt_resp = await client.get(
            "https://www.malt.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if malt_resp.status_code == 200:
            html2 = malt_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""

            if og_title2 and "Malt" in og_title2:
                # Format: "Full Name - Job | Malt"
                profile2 = og_title2.replace("| Malt", "").strip()
                parts2 = profile2.split(" - ", 1)
                full_name2 = parts2[0].strip()
                job2 = parts2[1].strip() if len(parts2) > 1 else ""

                if full_name2 and full_name2.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="jobboard_intel",
                        title="Malt: " + full_name2 + (" — " + job2[:40] if job2 else ""),
                        url="https://www.malt.com/profile/" + handle,
                        snippet="Malt: name=" + full_name2 + (" job=" + job2[:50] if job2 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "malt",
                              "value": handle,
                              "real_name": full_name2},
                    ))
    except Exception:
        pass

    # 3. Contra profile
    try:
        contra_resp = await client.get(
            "https://contra.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if contra_resp.status_code == 200:
            html3 = contra_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""

            if og_title3 and handle.lower() not in og_title3.lower():
                findings.append(Finding(
                    kind="signal", source="jobboard_intel",
                    title="Contra: " + og_title3[:60],
                    url="https://contra.com/@" + handle,
                    snippet="Contra: og_title=" + og_title3[:60],
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "contra",
                          "value": handle},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="jobboard_intel: no job profiles for @" + handle)
    return ModuleResult(findings=findings)
