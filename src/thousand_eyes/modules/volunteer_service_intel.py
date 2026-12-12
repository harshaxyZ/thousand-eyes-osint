from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def volunteer_service_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="volunteer_service_intel: no handle")
    findings: list[Finding] = []

    # VolunteerMatch
    try:
        resp = await client.get(
            f"https://www.volunteermatch.org/volunteers/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*VolunteerMatch.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "volunteer" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="volunteer_service_intel",
                        title=f"VolunteerMatch: @{handle} → {name}",
                        url=f"https://www.volunteermatch.org/volunteers/{handle}",
                        snippet=f"VolunteerMatch: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "volunteermatch", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Idealist
    try:
        id_resp = await client.get(
            f"https://www.idealist.org/profiles/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if id_resp.status_code == 200:
            html2 = id_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                id_name = re.sub(r'\s*[-–|]\s*Idealist.*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if id_name and len(id_name) > 2 and "idealist" not in id_name.lower():
                    findings.append(Finding(
                        kind="identity", source="volunteer_service_intel",
                        title=f"Idealist: @{handle} → {id_name}",
                        url=f"https://www.idealist.org/profiles/{handle}",
                        snippet=f"Idealist: name={id_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "idealist", "value": handle, "real_name": id_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"volunteer_service_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
