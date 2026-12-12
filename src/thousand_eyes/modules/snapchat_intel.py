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

    # Snap Map story preview (confirms the account exists and may expose display name)
    try:
        snap_resp = await client.get(
            f"https://story.snapchat.com/@{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if snap_resp.status_code == 200:
            snap_html = snap_resp.text
            sm = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', snap_html, re.IGNORECASE)
            if sm:
                snap_name = re.sub(r'\s*[-–|]\s*(Snapchat|Snap Map).*$', '', sm.group(1), flags=re.IGNORECASE).strip()
                if snap_name and len(snap_name) > 2 and "snapchat" not in snap_name.lower():
                    if not findings:
                        findings.append(Finding(
                            kind="identity", source="snapchat_intel",
                            title=f"Snapchat (Map): @{handle} → {snap_name}",
                            url=f"https://story.snapchat.com/@{handle}",
                            snippet=f"Snap Map story: name={snap_name}",
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": "snapchat",
                                  "value": handle, "real_name": snap_name},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"snapchat_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
