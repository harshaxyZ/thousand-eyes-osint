from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def portfolio_site_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="portfolio_site_intel: no handle")

    findings: list[Finding] = []

    for platform, url, strip_re in [
        ("behance", f"https://www.behance.net/{handle}", r"\s*[|]\s*Behance.*$"),
        ("dribbble", f"https://dribbble.com/{handle}", r"\s*[-–|]\s*Dribbble.*$"),
        ("artstation", f"https://www.artstation.com/{handle}", r"\s*[-–|]\s*ArtStation.*$"),
    ]:
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                if m:
                    name = re.sub(strip_re, "", m.group(1), flags=re.IGNORECASE).strip()
                    if name and platform not in name.lower() and len(name) > 2:
                        # Also try to get location from og:description for ArtStation
                        location = ""
                        if platform == "artstation":
                            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                            if desc_m:
                                location_m = re.search(r'(?:from|based in|lives in)\s+([A-Za-z ,]+)', desc_m.group(1), re.IGNORECASE)
                                location = location_m.group(1).strip() if location_m else ""
                        findings.append(Finding(
                            kind="identity", source="portfolio_site_intel",
                            title=f"{platform.title()}: @{handle} → {name}",
                            url=url,
                            snippet=f"{platform.title()}: name={name}" + (f" location={location}" if location else ""),
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": platform, "value": handle, "real_name": name, "location": location},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"portfolio_site_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
