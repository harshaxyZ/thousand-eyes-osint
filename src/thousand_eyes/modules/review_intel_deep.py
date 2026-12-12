from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def review_intel_deep(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="review_intel_deep: no handle")

    findings: list[Finding] = []

    for platform, url, strip_re in [
        ("trustpilot", f"https://www.trustpilot.com/users/{handle}", r"\s*[-–|]\s*Trustpilot.*$"),
        ("g2", f"https://www.g2.com/users/{handle}", r"\s*[-–|]\s*G2.*$"),
    ]:
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                if m:
                    name = re.sub(strip_re, "", m.group(1), flags=re.IGNORECASE).strip()
                    if name and platform not in name.lower() and len(name) > 2:
                        findings.append(Finding(
                            kind="identity", source="review_intel_deep",
                            title=f"{platform.title()}: @{handle} → {name}",
                            url=url,
                            snippet=f"{platform.title()}: name={name}",
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                        ))
        except Exception:
            pass

    # Capterra reviewer
    try:
        cap_resp = await client.get(
            f"https://www.capterra.com/p/{handle}/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cap_resp.status_code == 200:
            html_c = cap_resp.text
            mc = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html_c, re.IGNORECASE)
            if mc:
                name_c = re.sub(r"\s*[-–|]\s*Capterra.*$", "", mc.group(1), flags=re.IGNORECASE).strip()
                if name_c and "capterra" not in name_c.lower() and len(name_c) > 2:
                    findings.append(Finding(
                        kind="identity", source="review_intel_deep",
                        title=f"Capterra: @{handle} → {name_c}",
                        url=f"https://www.capterra.com/p/{handle}/",
                        snippet=f"Capterra: name={name_c}",
                        evidence="page_check", tier=2,
                        data={"class": "identity", "platform": "capterra", "value": handle, "real_name": name_c},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"review_intel_deep: no data for @{handle}")
    return ModuleResult(findings=findings)
