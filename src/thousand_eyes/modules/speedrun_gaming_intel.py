from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def speedrun_gaming_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="speedrun_gaming_intel: no handle")
    findings: list[Finding] = []

    try:
        resp = await client.get(
            f"https://www.speedrun.com/api/v1/users?lookup={handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            data = resp.json().get("data", [])
            if data:
                u = data[0]
                name = u.get("names", {}).get("international", "")
                country = u.get("location", {}).get("country", {}).get("names", {}).get("international", "")
                twitch = u.get("twitch", {}) or {}
                twitch_url = twitch.get("uri", "") if twitch else ""
                yt = u.get("youtube", {}) or {}
                yt_url = yt.get("uri", "") if yt else ""
                profile_url = f"https://www.speedrun.com/user/{handle}"
                if name:
                    findings.append(Finding(
                        kind="identity", source="speedrun_gaming_intel",
                        title=f"Speedrun.com: @{handle} → {name}",
                        url=profile_url,
                        snippet=f"Speedrun: name={name} country={country} twitch={twitch_url} youtube={yt_url}",
                        evidence="api_keyed", tier=1,
                        data={"class": "identity", "platform": "speedrun.com", "value": handle,
                              "real_name": name, "country": country},
                    ))
    except Exception:
        pass

    try:
        sg_resp = await client.get(
            f"https://www.start.gg/user/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sg_resp.status_code == 200:
            html = sg_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name2 = re.sub(r'\s*[-–|]\s*(start\.gg|smash\.gg).*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name2 and len(name2) > 2:
                    findings.append(Finding(
                        kind="identity", source="speedrun_gaming_intel",
                        title=f"start.gg: @{handle} → {name2}",
                        url=f"https://www.start.gg/user/{handle}",
                        snippet=f"start.gg: name={name2}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "start.gg", "value": handle, "real_name": name2},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"speedrun_gaming_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
