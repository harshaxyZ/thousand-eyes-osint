from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def username_variation_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="username_variation_intel: no handle")
    findings: list[Finding] = []

    # Namecheckr — multi-platform username availability check
    try:
        resp = await client.get(
            f"https://www.namecheckr.com/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            # Look for "taken" or "not available" indicators
            taken_matches = re.findall(r'(?:taken|claimed|registered)[^\n]*?([A-Za-z]+(?:\.[A-Za-z]+)+)', html, re.IGNORECASE)
            if taken_matches:
                platforms = list(set(taken_matches[:10]))
                findings.append(Finding(
                    kind="account", source="username_variation_intel",
                    title=f"Namecheckr: @{handle} taken on {len(platforms)} platform(s)",
                    url=f"https://www.namecheckr.com/{handle}",
                    snippet=f"Username taken on: {', '.join(platforms[:5])}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "namecheckr", "value": handle, "taken_on": platforms},
                ))
    except Exception:
        pass

    # Namechk — alternative
    try:
        nc_resp = await client.get(
            f"https://namechk.com/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if nc_resp.status_code == 200:
            html2 = nc_resp.text
            m = re.search(r'<title>([^<]+)</title>', html2, re.IGNORECASE)
            if m and handle.lower() in m.group(1).lower():
                findings.append(Finding(
                    kind="account", source="username_variation_intel",
                    title=f"Namechk: @{handle} username check",
                    url=f"https://namechk.com/{handle}",
                    snippet=f"Namechk username search for: {handle}",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "namechk", "value": handle},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"username_variation_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
