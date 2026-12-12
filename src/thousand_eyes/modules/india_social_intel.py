"""Indian social and professional platform intelligence."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
    return m.group(1).strip() if m else ""


async def india_social_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="india_social_intel: no handle")
    findings: list[Finding] = []

    checks = [
        ("https://www.kooapp.com/profile/" + handle, " - Koo", "koo", "Koo"),
        ("https://sharechat.com/profile/" + handle, " - ShareChat", "sharechat", "ShareChat"),
        ("https://internshala.com/student/" + handle + "/profile", " - Internshala", "internshala", "Internshala"),
        ("https://www.naukri.com/mnjuser/profile?id=" + handle, " - Naukri", "naukri", "Naukri"),
    ]
    for url, suffix, platform, label in checks:
        try:
            r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                name = re.sub(re.escape(suffix) + r".*$", "", _og(r.text), flags=re.I).strip()
                if name and name.lower() != handle.lower() and platform not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="india_social_intel",
                        title=label + ": @" + handle + " → " + name,
                        url=url,
                        snippet=label + ": handle=" + handle + " name=" + name,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="india_social_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
