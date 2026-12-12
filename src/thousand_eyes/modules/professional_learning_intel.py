from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def professional_learning_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="professional_learning_intel: no handle")
    findings: list[Finding] = []

    platforms = [
        ("coursera", f"https://www.coursera.org/instructor/~{handle}", r"Coursera"),
        ("edx", f"https://www.edx.org/bio/{handle}", r"edX"),
        ("pluralsight", f"https://app.pluralsight.com/profile/{handle}", r"Pluralsight"),
        ("udemy", f"https://www.udemy.com/user/{handle}/", r"Udemy"),
    ]

    for platform, url, strip_pat in platforms:
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                if m:
                    name = re.sub(rf'\s*[-–|]\s*{strip_pat}.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                    if name and len(name) > 2 and strip_pat.lower() not in name.lower():
                        findings.append(Finding(
                            kind="identity", source="professional_learning_intel",
                            title=f"{platform}: @{handle} → {name}",
                            url=url,
                            snippet=f"{platform}: name={name}",
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"professional_learning_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
