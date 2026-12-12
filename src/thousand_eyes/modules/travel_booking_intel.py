from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def travel_booking_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="travel_booking_intel: no handle")
    findings: list[Finding] = []

    # TripAdvisor member profile
    try:
        resp = await client.get(
            f"https://www.tripadvisor.com/members/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*TripAdvisor.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "tripadvisor" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="travel_booking_intel",
                        title=f"TripAdvisor: @{handle} → {name}",
                        url=f"https://www.tripadvisor.com/members/{handle}",
                        snippet=f"TripAdvisor: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "tripadvisor", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Couchsurfing
    try:
        cs_resp = await client.get(
            f"https://www.couchsurfing.com/people/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cs_resp.status_code == 200:
            html2 = cs_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                cs_name = re.sub(r'\s*[-–|]\s*(Couchsurfing|CouchSurfing).*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if cs_name and len(cs_name) > 2 and "couch" not in cs_name.lower():
                    findings.append(Finding(
                        kind="identity", source="travel_booking_intel",
                        title=f"Couchsurfing: @{handle} → {cs_name}",
                        url=f"https://www.couchsurfing.com/people/{handle}",
                        snippet=f"Couchsurfing: name={cs_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "couchsurfing", "value": handle, "real_name": cs_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"travel_booking_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
