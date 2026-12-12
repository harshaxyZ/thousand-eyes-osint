from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def food_cooking_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="food_cooking_intel: no handle")
    findings: list[Finding] = []

    platforms = [
        ("cookpad", f"https://cookpad.com/us/{handle}", r"Cookpad"),
        ("allrecipes", f"https://www.allrecipes.com/cook/{handle}", r"Allrecipes"),
        ("food52", f"https://food52.com/users/{handle}", r"Food52"),
    ]

    for platform, url, strip_pat in platforms:
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                if m:
                    name = re.sub(rf'\s*[-–|]\s*{strip_pat}.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                    if name and len(name) > 2 and strip_pat.lower()[:5] not in name.lower():
                        findings.append(Finding(
                            kind="identity", source="food_cooking_intel",
                            title=f"{platform}: @{handle} → {name}",
                            url=url, snippet=f"{platform}: name={name}",
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"food_cooking_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
