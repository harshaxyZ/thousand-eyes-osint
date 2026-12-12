from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def genealogy_heritage_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="genealogy_heritage_intel: no handle")
    findings: list[Finding] = []

    # Geni.com
    try:
        resp = await client.get(
            f"https://www.geni.com/people/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*Geni.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "geni" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="genealogy_heritage_intel",
                        title=f"Geni.com: {handle} → {name}",
                        url=f"https://www.geni.com/people/{handle}",
                        snippet=f"Geni genealogy: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "geni", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # FindAGrave
    try:
        fg_resp = await client.get(
            f"https://www.findagrave.com/memorial/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fg_resp.status_code == 200:
            html2 = fg_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                fg_name = re.sub(r'\s*[-–|]\s*(Find A Grave|FindAGrave).*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if fg_name and len(fg_name) > 2 and "grave" not in fg_name.lower():
                    findings.append(Finding(
                        kind="identity", source="genealogy_heritage_intel",
                        title=f"FindAGrave: {handle} → {fg_name}",
                        url=f"https://www.findagrave.com/memorial/{handle}",
                        snippet=f"FindAGrave record: name={fg_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "findagrave", "value": handle, "real_name": fg_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"genealogy_heritage_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
