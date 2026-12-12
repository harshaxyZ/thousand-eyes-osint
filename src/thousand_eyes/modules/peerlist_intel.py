"""Peerlist OSINT — developer portfolio platform.

Peerlist is a developer/tech professional portfolio site. Profiles contain:
  - Real name (required for account creation)
  - Current company and job title
  - Tech skills/stack
  - GitHub, LinkedIn, Twitter links
  - Experience history
  - Featured projects

og:title format: "{Name} - Peerlist"
No API key required.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def peerlist_intel(client: Client, seed: str) -> ModuleResult:
    """Peerlist developer portfolio: real name, company, tech skills."""
    handle = seed.strip().lstrip("@").split("/")[0]
    if not handle:
        return ModuleResult(skipped="peerlist_intel: no handle")

    findings: list[Finding] = []
    profile_url = f"https://peerlist.io/{handle}"

    # 1. Peerlist profile page
    try:
        resp = await client.get(
            profile_url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; bot)"},
        )
        if resp.status_code == 200:
            html = resp.text

            # og:title: "{Name} - Peerlist"
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                og_title = m.group(1).strip()
                name = re.sub(r'\s*[-–]\s*Peerlist\s*$', '', og_title, flags=re.IGNORECASE).strip()
                if name and name.lower() not in (handle.lower(), "peerlist"):
                    findings.append(Finding(
                        kind="identity", source="peerlist_intel",
                        title=f"Peerlist real name: {name}",
                        url=profile_url,
                        snippet=f"Peerlist og:title → {name}",
                        evidence="body_named", tier=1,
                        data={"class": "name", "value": name, "platform": "peerlist"},
                    ))

            # og:description — typically "Name at Company · Skills"
            m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m2:
                desc = m2.group(1).strip()
                if desc:
                    findings.append(Finding(
                        kind="signal", source="peerlist_intel",
                        title=f"Peerlist: @{handle}",
                        url=profile_url,
                        snippet=desc[:200],
                        evidence="handle_only", tier=2,
                        data={"class": "account", "platform": "peerlist", "value": handle},
                    ))

                    # Extract company from "Name at Company · ..."
                    m_company = re.search(r'\bat\s+([A-Z][^·•\|]+?)(?:\s*[·•\|]|$)', desc)
                    if m_company:
                        company = m_company.group(1).strip()
                        if company and len(company) > 1:
                            findings.append(Finding(
                                kind="identity", source="peerlist_intel",
                                title=f"Peerlist employer: {company}",
                                url=profile_url,
                                snippet=f"Peerlist: at {company}",
                                evidence="body_named", tier=1,
                                data={"class": "employer", "value": company, "platform": "peerlist"},
                            ))

            # Extract GitHub link
            gh_match = re.search(r'href="https://github\.com/([^"/?]+)"', html)
            if gh_match:
                gh_handle = gh_match.group(1).strip()
                if gh_handle and gh_handle.lower() != handle.lower():
                    findings.append(Finding(
                        kind="signal", source="peerlist_intel",
                        title=f"Peerlist → GitHub: {gh_handle}",
                        url=f"https://github.com/{gh_handle}",
                        snippet=f"Peerlist profile links GitHub: {gh_handle}",
                        evidence="body_named", tier=2,
                        data={"class": "account", "platform": "github", "value": gh_handle},
                    ))

            # Extract LinkedIn link
            li_match = re.search(r'href="https://(?:www\.)?linkedin\.com/in/([^"/?]+)"', html)
            if li_match:
                li_handle = li_match.group(1).strip()
                if li_handle:
                    findings.append(Finding(
                        kind="signal", source="peerlist_intel",
                        title=f"Peerlist → LinkedIn: {li_handle}",
                        url=f"https://www.linkedin.com/in/{li_handle}",
                        snippet=f"Peerlist profile links LinkedIn: {li_handle}",
                        evidence="body_named", tier=2,
                        data={"class": "account", "platform": "linkedin", "value": li_handle},
                    ))

            # Extract Twitter link
            tw_match = re.search(r'href="https://(?:twitter\.com|x\.com)/([^"/?]+)"', html)
            if tw_match:
                tw_handle = tw_match.group(1).strip()
                if tw_handle and tw_handle not in ("intent", "share"):
                    findings.append(Finding(
                        kind="signal", source="peerlist_intel",
                        title=f"Peerlist → Twitter: @{tw_handle}",
                        url=f"https://twitter.com/{tw_handle}",
                        snippet=f"Peerlist profile links Twitter: @{tw_handle}",
                        evidence="body_named", tier=2,
                        data={"class": "account", "platform": "twitter", "value": tw_handle},
                    ))

            # Extract skills from JSON-LD or meta tags
            skills_match = re.findall(r'"skill(?:s)?"\s*:\s*"([^"]+)"', html, re.IGNORECASE)
            if not skills_match:
                # Try structured data approach
                skills_match = re.findall(r'(?:skill|technology)[^>]*>([A-Za-z+#.]+(?:\s*,\s*[A-Za-z+#.]+){1,})', html[:20000])
            if skills_match:
                skills_str = skills_match[0][:100]
                findings.append(Finding(
                    kind="signal", source="peerlist_intel",
                    title=f"Peerlist skills: {skills_str[:60]}",
                    url=profile_url,
                    snippet=f"Tech skills: {skills_str}",
                    evidence="handle_only", tier=3,
                    data={"class": "metric", "value": skills_str, "platform": "peerlist"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"peerlist_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
