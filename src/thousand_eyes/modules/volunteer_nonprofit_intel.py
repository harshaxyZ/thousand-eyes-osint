from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def volunteer_nonprofit_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="volunteer_nonprofit_intel: no handle")
    findings: list[Finding] = []

    platforms = [
        ("ko-fi", f"https://ko-fi.com/{handle}", r"Ko[-\s]?fi"),
        ("opencollective", f"https://opencollective.com/{handle}", r"Open Collective"),
        ("buymeacoffee", f"https://www.buymeacoffee.com/{handle}", r"Buy Me a Coffee"),
        ("patreon", f"https://www.patreon.com/{handle}", r"Patreon"),
    ]

    for platform, url, strip_pat in platforms:
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                if m:
                    name = re.sub(rf'\s*[-–|]\s*{strip_pat}.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                    if name and len(name) > 2:
                        findings.append(Finding(
                            kind="identity", source="volunteer_nonprofit_intel",
                            title=f"{platform}: @{handle} → {name}",
                            url=url,
                            snippet=f"{platform}: name={name}",
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"volunteer_nonprofit_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
