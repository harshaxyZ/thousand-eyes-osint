"""OpenCorporates, tech community, and business review platform intelligence."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
    return m.group(1).strip() if m else ""


async def open_corporate_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="open_corporate_intel: no handle")
    findings: list[Finding] = []

    # Lobsters (tech community)
    try:
        r = await client.get("https://lobste.rs/u/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*Lobsters.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "lobsters" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="open_corporate_intel",
                    title="Lobsters: @" + handle + " → " + name,
                    url="https://lobste.rs/u/" + handle,
                    snippet="Lobsters: handle=" + handle + " name=" + name + " [tech community + submissions]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "lobsters", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # G2 reviewer profile
    try:
        r = await client.get("https://www.g2.com/users/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*G2.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "g2" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="open_corporate_intel",
                    title="G2: @" + handle + " → " + name,
                    url="https://www.g2.com/users/" + handle,
                    snippet="G2: handle=" + handle + " name=" + name + " [software reviews + company role]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "g2", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    # Trustpilot reviewer
    try:
        r = await client.get("https://www.trustpilot.com/users/" + handle, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            name = re.sub(r"\s*-\s*Trustpilot.*$", "", _og(r.text), flags=re.I).strip()
            if name and name.lower() != handle.lower() and "trustpilot" not in name.lower():
                findings.append(Finding(
                    kind="identity", source="open_corporate_intel",
                    title="Trustpilot: @" + handle + " → " + name,
                    url="https://www.trustpilot.com/users/" + handle,
                    snippet="Trustpilot: handle=" + handle + " name=" + name + " [business reviews + location]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "trustpilot", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="open_corporate_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
