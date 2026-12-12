from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def gaming_platform_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="gaming_platform_intel: no handle")
    findings: list[Finding] = []

    # Xbox Gamertag — open API
    try:
        resp = await client.get(
            f"https://xboxapi.com/v2/xuid/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            xuid = resp.text.strip().strip('"')
            if xuid and xuid.isdigit():
                findings.append(Finding(
                    kind="identity", source="gaming_platform_intel",
                    title=f"Xbox: @{handle} exists (xuid={xuid})",
                    url=f"https://www.xbox.com/en-US/play/user/{handle}",
                    snippet=f"Xbox gamertag confirmed: {handle}",
                    evidence="api_keyed", tier=1,
                    data={"class": "identity", "platform": "xbox", "value": handle, "xuid": xuid},
                ))
    except Exception:
        pass

    # PSN profile page
    try:
        psn_resp = await client.get(
            f"https://my.playstation.com/profile/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if psn_resp.status_code == 200:
            html = psn_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*PlayStation.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "playstation" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="gaming_platform_intel",
                        title=f"PlayStation: @{handle} → {name}",
                        url=f"https://my.playstation.com/profile/{handle}",
                        snippet=f"PSN: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "psn", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Twitch — using their helix API without key (public endpoint)
    try:
        tw_resp = await client.get(
            f"https://www.twitch.tv/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tw_resp.status_code == 200:
            html3 = tw_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            if m3:
                tw_name = re.sub(r'\s*[-–|]\s*Twitch.*$', '', m3.group(1), flags=re.IGNORECASE).strip()
                if tw_name and len(tw_name) > 2 and "twitch" not in tw_name.lower():
                    findings.append(Finding(
                        kind="identity", source="gaming_platform_intel",
                        title=f"Twitch: @{handle} → {tw_name}",
                        url=f"https://www.twitch.tv/{handle}",
                        snippet=f"Twitch: name={tw_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "twitch", "value": handle, "real_name": tw_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"gaming_platform_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
