from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def niche_social_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="niche_social_intel: no handle")

    findings: list[Finding] = []

    for platform, url_tpl, strip_re in [
        ("ello", f"https://ello.co/{handle}", r"\s*[-–|]\s*Ello.*$"),
        ("minds", f"https://www.minds.com/{handle}", r"\s*[-–|]\s*Minds.*$"),
        ("gettr", f"https://gettr.com/user/{handle}", r"\s*[-–|]\s*GETTR.*$"),
    ]:
        try:
            resp = await client.get(url_tpl, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                if m:
                    name = re.sub(strip_re, "", m.group(1), flags=re.IGNORECASE).strip()
                    if name and platform not in name.lower() and len(name) > 2:
                        findings.append(Finding(
                            kind="identity", source="niche_social_intel",
                            title=f"{platform.title()}: @{handle} → {name}",
                            url=url_tpl,
                            snippet=f"{platform.title()}: name={name}",
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"niche_social_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
