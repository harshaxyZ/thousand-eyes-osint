from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def location_checkin_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="location_checkin_intel: no handle")
    findings: list[Finding] = []

    platforms = [
        ("foursquare", f"https://foursquare.com/user/{handle}", r"Foursquare"),
        ("alltrails", f"https://www.alltrails.com/members/{handle}", r"AllTrails"),
        ("komoot", f"https://www.komoot.com/user/{handle}", r"komoot"),
        ("wikiloc", f"https://www.wikiloc.com/wikiloc/user.do?id={handle}", r"Wikiloc"),
    ]

    for platform, url, strip_pat in platforms:
        try:
            resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200:
                html = resp.text
                m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                if m:
                    name = re.sub(rf'\s*[-–|]\s*{strip_pat}.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                    if name and len(name) > 2 and strip_pat.lower().split("\\")[0] not in name.lower():
                        findings.append(Finding(
                            kind="identity", source="location_checkin_intel",
                            title=f"{platform}: @{handle} → {name}",
                            url=url,
                            snippet=f"{platform}: name={name}",
                            evidence="page_check", tier=1,
                            data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error=f"location_checkin_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
