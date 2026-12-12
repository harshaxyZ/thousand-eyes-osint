"""Job history OSINT — LinkedIn, Wellfound, Crunchbase.

Extracts professional history and identity from career platforms:
  - LinkedIn (keyless HTML): og:title "Name - Title - Company | LinkedIn"
  - Wellfound/AngelList: og:title "Name - Wellfound" with startup founder/job info
  - Crunchbase: og:title for person pages with employer and role

No API key required (HTML scraping only).
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def job_history_intel(client: Client, seed: str) -> ModuleResult:
    """LinkedIn, Wellfound, Crunchbase: job history and employer identification."""
    is_email = "@" in seed
    handle = (seed.split("@")[0] if is_email else seed).strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="job_history_intel: no handle")

    findings: list[Finding] = []

    # 1. LinkedIn public profile (keyless og:title scrape)
    try:
        li_resp = await client.get(
            f"https://www.linkedin.com/in/{handle}",
            headers={
                "User-Agent": "LinkedInBot/1.0 (compatible; Mozilla/5.0; Apache-HttpClient/4.1.1 +http://www.linkedin.com)",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if li_resp.status_code == 200:
            html = li_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if not m:
                m = re.search(r'<title>([^<|]+)', html, re.IGNORECASE)
            if m:
                og_title = m.group(1).strip()
                # Format: "Name - Job Title - Company | LinkedIn" or "Name | LinkedIn"
                # Strip LinkedIn suffix
                title_clean = re.sub(r'\s*[|]\s*LinkedIn\s*$', '', og_title, flags=re.IGNORECASE).strip()
                parts = [p.strip() for p in re.split(r'\s*[-–]\s*', title_clean) if p.strip()]

                if parts:
                    name = parts[0]
                    if name and name.lower() not in (handle.lower(), "linkedin", ""):
                        findings.append(Finding(
                            kind="identity", source="job_history_intel",
                            title=f"LinkedIn: {name}",
                            url=f"https://www.linkedin.com/in/{handle}",
                            snippet=f"LinkedIn og:title → {name}",
                            evidence="body_named", tier=1,
                            data={"class": "name", "value": name, "platform": "linkedin"},
                        ))

                    if len(parts) >= 2:
                        job_title = parts[1]
                        if job_title and len(job_title) > 2:
                            findings.append(Finding(
                                kind="identity", source="job_history_intel",
                                title=f"LinkedIn job title: {job_title[:80]}",
                                url=f"https://www.linkedin.com/in/{handle}",
                                snippet=f"LinkedIn: title={job_title}",
                                evidence="body_named", tier=1,
                                data={"class": "occupation", "value": job_title, "platform": "linkedin"},
                            ))

                    if len(parts) >= 3:
                        company = parts[2]
                        if company and len(company) > 1:
                            findings.append(Finding(
                                kind="identity", source="job_history_intel",
                                title=f"LinkedIn employer: {company[:80]}",
                                url=f"https://www.linkedin.com/in/{handle}",
                                snippet=f"LinkedIn: company={company}",
                                evidence="body_named", tier=1,
                                data={"class": "employer", "value": company, "platform": "linkedin"},
                            ))

                    findings.append(Finding(
                        kind="account", source="job_history_intel",
                        title=f"LinkedIn: {title_clean[:80]}",
                        url=f"https://www.linkedin.com/in/{handle}",
                        snippet=title_clean[:160],
                        evidence="handle_only", tier=2,
                        data={"class": "account", "platform": "linkedin", "value": handle},
                    ))
    except Exception:
        pass

    # 2. Wellfound (AngelList) — startup founder/job profiles
    try:
        wf_resp = await client.get(
            f"https://wellfound.com/u/{handle}",
            headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
        )
        # Wellfound may also use /{handle} directly
        if wf_resp.status_code not in (200, 301, 302):
            wf_resp = await client.get(
                f"https://wellfound.com/{handle}",
                headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
            )
        if wf_resp.status_code == 200:
            html2 = wf_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                og_title2 = m2.group(1).strip()
                # Format: "Name - Wellfound" or "Name | Wellfound"
                name2 = re.sub(r'\s*[-–|]\s*Wellfound.*$', '', og_title2, flags=re.IGNORECASE).strip()
                if name2 and name2.lower() not in (handle.lower(), "wellfound", "angellist"):
                    findings.append(Finding(
                        kind="identity", source="job_history_intel",
                        title=f"Wellfound: {name2}",
                        url=f"https://wellfound.com/u/{handle}",
                        snippet=f"Wellfound og:title → {name2}",
                        evidence="body_named", tier=1,
                        data={"class": "name", "value": name2, "platform": "wellfound"},
                    ))
                findings.append(Finding(
                    kind="account", source="job_history_intel",
                    title=f"Wellfound: @{handle}",
                    url=f"https://wellfound.com/u/{handle}",
                    snippet=name2 if name2 else "Wellfound startup profile found",
                    evidence="handle_only", tier=2,
                    data={"class": "account", "platform": "wellfound", "value": handle},
                ))

                # og:description often has role and company
                m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
                if m3:
                    desc2 = m3.group(1).strip()
                    if desc2 and len(desc2) > 5:
                        findings.append(Finding(
                            kind="signal", source="job_history_intel",
                            title=f"Wellfound headline",
                            url=f"https://wellfound.com/u/{handle}",
                            snippet=desc2[:200],
                            evidence="body_named", tier=2,
                            data={"class": "bio", "value": desc2[:300], "platform": "wellfound"},
                        ))
    except Exception:
        pass

    # 3. Crunchbase person page
    try:
        cb_resp = await client.get(
            f"https://www.crunchbase.com/person/{handle}",
            headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
        )
        if cb_resp.status_code == 200:
            html3 = cb_resp.text
            m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            if m4:
                og_title4 = m4.group(1).strip()
                # Format: "Name - Company | Crunchbase"
                name4 = re.sub(r'\s*[|–-]\s*Crunchbase.*$', '', og_title4, flags=re.IGNORECASE).strip()
                cb_parts = [p.strip() for p in re.split(r'\s*[-–]\s*', name4) if p.strip()]

                if cb_parts:
                    cb_name = cb_parts[0]
                    if cb_name and cb_name.lower() not in (handle.lower(), "crunchbase"):
                        findings.append(Finding(
                            kind="identity", source="job_history_intel",
                            title=f"Crunchbase: {cb_name}",
                            url=f"https://www.crunchbase.com/person/{handle}",
                            snippet=f"Crunchbase og:title → {cb_name}",
                            evidence="body_named", tier=1,
                            data={"class": "name", "value": cb_name, "platform": "crunchbase"},
                        ))

                    if len(cb_parts) >= 2:
                        cb_company = cb_parts[1]
                        if cb_company and len(cb_company) > 1:
                            findings.append(Finding(
                                kind="identity", source="job_history_intel",
                                title=f"Crunchbase employer: {cb_company[:80]}",
                                url=f"https://www.crunchbase.com/person/{handle}",
                                snippet=f"Crunchbase: company={cb_company}",
                                evidence="body_named", tier=1,
                                data={"class": "employer", "value": cb_company, "platform": "crunchbase"},
                            ))

                findings.append(Finding(
                    kind="account", source="job_history_intel",
                    title=f"Crunchbase: {handle}",
                    url=f"https://www.crunchbase.com/person/{handle}",
                    snippet=name4 if name4 else "Crunchbase profile found",
                    evidence="handle_only", tier=2,
                    data={"class": "account", "platform": "crunchbase", "value": handle},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"job_history_intel: no job data for @{handle}")
    return ModuleResult(findings=findings)
