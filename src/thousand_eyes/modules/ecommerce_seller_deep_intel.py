from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def ecommerce_seller_deep_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="ecommerce_seller_deep_intel: no handle")

    findings: list[Finding] = []

    for platform, url, strip_re in [
        ("etsy", f"https://www.etsy.com/shop/{handle}", r"\s*[|]\s*Etsy.*$"),
        ("poshmark", f"https://poshmark.com/closet/{handle}", r"\s*[-–|]\s*Poshmark.*$"),
        ("depop", f"https://www.depop.com/{handle}", r"\s*[-–|]\s*Depop.*$"),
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
                            kind="identity", source="ecommerce_seller_deep_intel",
                            title=f"{platform.title()}: @{handle} → {name}",
                            url=url,
                            snippet=f"{platform.title()}: name={name}",
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"ecommerce_seller_deep_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
