"""AngelList / Wellfound personal profile OSINT.

  1. GET https://wellfound.com/u/{handle}
     og:title: "{Name} | Wellfound" → extract name
     og:description: job title + company + skills
  2. GET https://angel.co/{handle}
     Redirects to Wellfound; check response URL for confirmation.
  3. Also try F6S startup community:
     GET https://www.f6s.com/{handle}
     og:title: "{Name} on F6S"
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def angellist_intel(client: Client, seed: str) -> ModuleResult:
    """Wellfound (AngelList) + Angel.co + F6S profile scraper."""
    handle = seed.strip()
    if not handle:
        return ModuleResult(skipped="angellist_intel: empty handle")

    findings: list[Finding] = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9",
    }

    def extract_og(html: str, prop: str) -> str:
        m = re.search(
            r'<meta[^>]+property=["\']og:' + prop + r'["\'][^>]+content=["\']([^"\']{1,400})["\']',
            html,
        )
        if not m:
            m = re.search(
                r'<meta[^>]+content=["\']([^"\']{1,400})["\'][^>]+property=["\']og:' + prop + r'["\']',
                html,
            )
        return m.group(1).strip() if m else ""

    # 1. Wellfound (formerly AngelList Talent)
    wf_url = "https://wellfound.com/u/" + handle
    try:
        resp = await client.get(wf_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            og_title = extract_og(html, "title")
            og_desc = extract_og(html, "description")

            # Title: "Name | Wellfound" or "Name | AngelList Talent"
            if og_title and "|" in og_title and (
                "wellfound" in og_title.lower() or "angellist" in og_title.lower()
            ):
                name = og_title.split("|")[0].strip()
                if name and len(name) > 1:
                    findings.append(Finding(
                        kind="identity", source="angellist_intel",
                        title="Wellfound profile: " + name,
                        url=wf_url,
                        snippet="og:title: " + og_title,
                        evidence="profile_page", tier=2,
                        data={"class": "real_name", "value": name},
                    ))

            if og_desc and len(og_desc) > 5:
                findings.append(Finding(
                    kind="signal", source="angellist_intel",
                    title="Wellfound bio: " + og_desc[:60],
                    url=wf_url,
                    snippet=og_desc[:300],
                    evidence="profile_page", tier=2,
                    data={"class": "bio", "value": og_desc[:300]},
                ))

            # Job title / company from JSON-LD
            m_role = re.search(r'"jobTitle"\s*:\s*"([^"]{2,80})"', html)
            m_co = re.search(r'"worksFor"\s*.*?"name"\s*:\s*"([^"]{2,80})"', html)
            if m_role:
                findings.append(Finding(
                    kind="signal", source="angellist_intel",
                    title="Job title: " + m_role.group(1),
                    url=wf_url,
                    snippet="Role from Wellfound: " + m_role.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": m_role.group(1)},
                ))
            if m_co:
                findings.append(Finding(
                    kind="signal", source="angellist_intel",
                    title="Employer: " + m_co.group(1),
                    url=wf_url,
                    snippet="Company from Wellfound: " + m_co.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "employer", "value": m_co.group(1)},
                ))
    except Exception:
        pass

    # 2. angel.co redirect check
    if not findings:
        angel_url = "https://angel.co/" + handle
        try:
            resp = await client.get(angel_url, headers=headers, follow_redirects=True)
            if resp.status_code == 200:
                html = resp.text
                og_title = extract_og(html, "title")
                if og_title and "|" in og_title:
                    name = og_title.split("|")[0].strip()
                    if name and len(name) > 1:
                        findings.append(Finding(
                            kind="identity", source="angellist_intel",
                            title="AngelList profile: " + name,
                            url=angel_url,
                            snippet="og:title: " + og_title,
                            evidence="profile_page", tier=2,
                            data={"class": "real_name", "value": name},
                        ))
        except Exception:
            pass

    # 3. F6S startup community
    f6s_url = "https://www.f6s.com/" + handle
    try:
        resp = await client.get(f6s_url, headers=headers, follow_redirects=True)
        if resp.status_code == 200:
            html = resp.text
            og_title = extract_og(html, "title")
            og_desc = extract_og(html, "description")
            if og_title and "f6s" in og_title.lower():
                name = og_title.replace(" on F6S", "").replace(" | F6S", "").strip()
                if name and len(name) > 1:
                    findings.append(Finding(
                        kind="account", source="angellist_intel",
                        title="F6S profile: " + name,
                        url=f6s_url,
                        snippet=og_desc[:200] if og_desc else "F6S startup community profile",
                        evidence="profile_page", tier=3,
                        data={"class": "real_name", "value": name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="angellist_intel: no profile found for: " + handle)
    return ModuleResult(findings=findings)
