from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def sports_fitness_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="sports_fitness_intel: no handle")
    findings: list[Finding] = []

    # Strava public profile
    try:
        resp = await client.get(
            f"https://www.strava.com/athletes/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*Strava.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "strava" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="sports_fitness_intel",
                        title=f"Strava: @{handle} → {name}",
                        url=f"https://www.strava.com/athletes/{handle}",
                        snippet=f"Strava athlete: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "strava", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Garmin Connect
    try:
        gc_resp = await client.get(
            f"https://connect.garmin.com/modern/profile/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gc_resp.status_code == 200:
            html2 = gc_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                gc_name = re.sub(r'\s*[-–|]\s*Garmin.*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if gc_name and len(gc_name) > 2 and "garmin" not in gc_name.lower():
                    findings.append(Finding(
                        kind="identity", source="sports_fitness_intel",
                        title=f"Garmin Connect: @{handle} → {gc_name}",
                        url=f"https://connect.garmin.com/modern/profile/{handle}",
                        snippet=f"Garmin: name={gc_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "garmin", "value": handle, "real_name": gc_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"sports_fitness_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
