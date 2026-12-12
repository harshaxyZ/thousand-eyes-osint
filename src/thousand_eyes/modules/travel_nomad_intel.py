from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def travel_nomad_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="travel_nomad_intel: no handle")

    findings: list[Finding] = []

    try:
        resp = await client.get(
            f"https://nomadlist.com/@{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r"\s*[-–|]\s*Nomad List.*$", "", m.group(1), flags=re.IGNORECASE).strip()
                if name and "nomad" not in name.lower() and len(name) > 2:
                    loc_m = re.search(r'"location"\s*:\s*"([^"]+)"', html)
                    loc = loc_m.group(1) if loc_m else ""
                    findings.append(Finding(
                        kind="identity", source="travel_nomad_intel",
                        title=f"Nomadlist: @{handle} → {name}",
                        url=f"https://nomadlist.com/@{handle}",
                        snippet=f"Nomadlist: name={name}" + (f" location={loc}" if loc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "nomadlist", "value": handle, "real_name": name, "location": loc},
                    ))
    except Exception:
        pass

    try:
        resp2 = await client.get(
            f"https://www.inaturalist.org/people/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp2.status_code == 200:
            html2 = resp2.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                name2 = re.sub(r"\s*[-–|]\s*iNaturalist.*$", "", m2.group(1), flags=re.IGNORECASE).strip()
                if name2 and "inaturalist" not in name2.lower() and len(name2) > 2:
                    findings.append(Finding(
                        kind="identity", source="travel_nomad_intel",
                        title=f"iNaturalist: @{handle} → {name2}",
                        url=f"https://www.inaturalist.org/people/{handle}",
                        snippet=f"iNaturalist: name={name2}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "inaturalist", "value": handle, "real_name": name2},
                    ))
    except Exception:
        pass

    try:
        resp3 = await client.get(
            f"https://www.couchsurfing.com/people/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp3.status_code == 200:
            html3 = resp3.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            if m3:
                name3 = re.sub(r"\s*[-–|]\s*Couchsurfing.*$", "", m3.group(1), flags=re.IGNORECASE).strip()
                if name3 and "couchsurfing" not in name3.lower() and len(name3) > 2:
                    findings.append(Finding(
                        kind="identity", source="travel_nomad_intel",
                        title=f"Couchsurfing: @{handle} → {name3}",
                        url=f"https://www.couchsurfing.com/people/{handle}",
                        snippet=f"Couchsurfing: name={name3}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "couchsurfing", "value": handle, "real_name": name3},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"travel_nomad_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
