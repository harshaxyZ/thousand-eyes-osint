from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def academic_research_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="academic_research_intel: no handle")
    findings: list[Finding] = []

    # ResearchGate
    try:
        resp = await client.get(
            f"https://www.researchgate.net/profile/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*(ResearchGate|Profile).*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "researchgate" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="academic_research_intel",
                        title=f"ResearchGate: @{handle} → {name}",
                        url=f"https://www.researchgate.net/profile/{handle}",
                        snippet=f"ResearchGate: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "researchgate", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Academia.edu
    try:
        ac_resp = await client.get(
            f"https://independent.academia.edu/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ac_resp.status_code == 200:
            html2 = ac_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                ac_name = re.sub(r'\s*[-–|]\s*(Academia\.edu|Academia).*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if ac_name and len(ac_name) > 2 and "academia" not in ac_name.lower():
                    findings.append(Finding(
                        kind="identity", source="academic_research_intel",
                        title=f"Academia.edu: @{handle} → {ac_name}",
                        url=f"https://independent.academia.edu/{handle}",
                        snippet=f"Academia.edu: name={ac_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "academia.edu", "value": handle, "real_name": ac_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"academic_research_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
