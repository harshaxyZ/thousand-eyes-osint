from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def knowledge_sharing_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="knowledge_sharing_intel: no handle")

    findings: list[Finding] = []

    try:
        resp = await client.get(
            f"https://www.slideshare.net/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r"\s*[-–|]\s*SlideShare.*$", "", m.group(1), flags=re.IGNORECASE).strip()
                if name and "slideshare" not in name.lower() and len(name) > 2:
                    findings.append(Finding(
                        kind="identity", source="knowledge_sharing_intel",
                        title=f"SlideShare: @{handle} → {name}",
                        url=f"https://www.slideshare.net/{handle}",
                        snippet=f"SlideShare: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "slideshare", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    try:
        resp2 = await client.get(
            f"https://www.researchgate.net/profile/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp2.status_code == 200:
            html2 = resp2.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                name2 = re.sub(r"\s*[-–|]\s*ResearchGate.*$", "", m2.group(1), flags=re.IGNORECASE).strip()
                if name2 and "researchgate" not in name2.lower() and len(name2) > 2:
                    findings.append(Finding(
                        kind="identity", source="knowledge_sharing_intel",
                        title=f"ResearchGate: @{handle} → {name2}",
                        url=f"https://www.researchgate.net/profile/{handle}",
                        snippet=f"ResearchGate: name={name2}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "researchgate", "value": handle, "real_name": name2},
                    ))
    except Exception:
        pass

    try:
        resp3 = await client.get(
            f"https://independent.academia.edu/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp3.status_code == 200:
            html3 = resp3.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            if m3:
                name3 = re.sub(r"\s*[-–|]\s*Academia\.edu.*$", "", m3.group(1), flags=re.IGNORECASE).strip()
                if name3 and "academia" not in name3.lower() and len(name3) > 2:
                    findings.append(Finding(
                        kind="identity", source="knowledge_sharing_intel",
                        title=f"Academia.edu: @{handle} → {name3}",
                        url=f"https://independent.academia.edu/{handle}",
                        snippet=f"Academia.edu: name={name3}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "academia_edu", "value": handle, "real_name": name3},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"knowledge_sharing_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
