from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def discord_community_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="discord_community_intel: no handle")
    findings: list[Finding] = []

    # Disboard.org — public Discord server listings by creator
    try:
        resp = await client.get(
            f"https://disboard.org/servers/tag/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            # Look for server count
            m = re.search(r'(\d+)\s+server', html, re.IGNORECASE)
            if m and int(m.group(1)) > 0:
                findings.append(Finding(
                    kind="identity", source="discord_community_intel",
                    title=f"Disboard: tag '{handle}' — {m.group(1)} Discord server(s)",
                    url=f"https://disboard.org/servers/tag/{handle}",
                    snippet=f"Discord servers tagged '{handle}': {m.group(1)}",
                    evidence="page_check", tier=2,
                    data={"class": "identity", "platform": "disboard", "value": handle},
                ))
    except Exception:
        pass

    # Top.gg (Discord bot list) — user profile
    try:
        tg_resp = await client.get(
            f"https://top.gg/user/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tg_resp.status_code == 200:
            html2 = tg_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                name = re.sub(r'\s*[-–|]\s*Top\.gg.*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "top.gg" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="discord_community_intel",
                        title=f"Top.gg: @{handle} → {name}",
                        url=f"https://top.gg/user/{handle}",
                        snippet=f"Top.gg Discord bot developer: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "top.gg", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"discord_community_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
