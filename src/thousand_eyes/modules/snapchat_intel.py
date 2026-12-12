from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def snapchat_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="snapchat_intel: no handle")
    findings: list[Finding] = []

    # Snapchat public profile
    try:
        resp = await client.get(
            f"https://www.snapchat.com/add/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*(Snapchat|Add me).*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "snapchat" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="snapchat_intel",
                        title=f"Snapchat: @{handle} → {name}",
                        url=f"https://www.snapchat.com/add/{handle}",
                        snippet=f"Snapchat profile: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "snapchat", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"snapchat_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
