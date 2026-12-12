from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def pinterest_deep_intel2(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="pinterest_deep_intel2: no handle")
    findings: list[Finding] = []

    # Pinterest profile — og:title
    try:
        resp = await client.get(
            f"https://www.pinterest.com/{handle}/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*Pinterest.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "pinterest" not in name.lower():
                    # Pinterest og:title format is "Name (username) on Pinterest"
                    name2 = re.sub(r'\s*\([^)]+\)\s*on\s*Pinterest.*$', '', name, flags=re.IGNORECASE).strip()
                    if name2:
                        name = name2
                    findings.append(Finding(
                        kind="identity", source="pinterest_deep_intel2",
                        title=f"Pinterest: @{handle} → {name}",
                        url=f"https://www.pinterest.com/{handle}/",
                        snippet=f"Pinterest: real_name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "pinterest", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"pinterest_deep_intel2: no data for @{handle}")
    return ModuleResult(findings=findings)
