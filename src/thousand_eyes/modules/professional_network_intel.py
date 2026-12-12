from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def professional_network_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="professional_network_intel: no handle")
    findings: list[Finding] = []

    # AngelList/Wellfound
    try:
        resp = await client.get(
            f"https://wellfound.com/u/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*(Wellfound|AngelList).*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "wellfound" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="professional_network_intel",
                        title=f"Wellfound: @{handle} → {name}",
                        url=f"https://wellfound.com/u/{handle}",
                        snippet=f"Wellfound (startup jobs): name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "wellfound", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Xing (German professional network)
    try:
        xing_resp = await client.get(
            f"https://www.xing.com/profile/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if xing_resp.status_code == 200:
            html2 = xing_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                xing_name = re.sub(r'\s*[-–|]\s*XING.*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if xing_name and len(xing_name) > 2 and "xing" not in xing_name.lower():
                    findings.append(Finding(
                        kind="identity", source="professional_network_intel",
                        title=f"XING: @{handle} → {xing_name}",
                        url=f"https://www.xing.com/profile/{handle}",
                        snippet=f"XING (Germany): name={xing_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "xing", "value": handle, "real_name": xing_name},
                    ))
    except Exception:
        pass

    # Meetup
    try:
        mu_resp = await client.get(
            f"https://www.meetup.com/members/{handle}/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mu_resp.status_code == 200:
            html3 = mu_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            if m3:
                mu_name = re.sub(r'\s*[-–|]\s*Meetup.*$', '', m3.group(1), flags=re.IGNORECASE).strip()
                if mu_name and len(mu_name) > 2 and "meetup" not in mu_name.lower():
                    findings.append(Finding(
                        kind="identity", source="professional_network_intel",
                        title=f"Meetup: @{handle} → {mu_name}",
                        url=f"https://www.meetup.com/members/{handle}/",
                        snippet=f"Meetup: name={mu_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "meetup", "value": handle, "real_name": mu_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"professional_network_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
