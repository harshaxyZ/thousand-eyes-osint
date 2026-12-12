from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def political_civic_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="political_civic_intel: no handle")
    findings: list[Finding] = []

    # Change.org petition creator
    try:
        resp = await client.get(
            f"https://www.change.org/p?user_id={handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m and handle.lower() in resp.url.lower():
                name = re.sub(r'\s*[-–|]\s*Change\.org.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2:
                    findings.append(Finding(
                        kind="identity", source="political_civic_intel",
                        title=f"Change.org: @{handle} → {name}",
                        url=f"https://www.change.org/p?user_id={handle}",
                        snippet=f"Change.org: name={name}",
                        evidence="page_check", tier=2,
                        data={"class": "identity", "platform": "change.org", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Vote.org profile lookup (by name) — skip, no handle

    # Ballotpedia — public figure lookup
    try:
        bp_resp = await client.get(
            f"https://ballotpedia.org/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bp_resp.status_code == 200:
            html2 = bp_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                bp_name = re.sub(r'\s*[-–|]\s*Ballotpedia.*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if bp_name and len(bp_name) > 2 and "ballotpedia" not in bp_name.lower():
                    findings.append(Finding(
                        kind="identity", source="political_civic_intel",
                        title=f"Ballotpedia: {handle} → {bp_name}",
                        url=f"https://ballotpedia.org/{handle}",
                        snippet=f"Ballotpedia political figure: name={bp_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "ballotpedia", "value": handle, "real_name": bp_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"political_civic_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
