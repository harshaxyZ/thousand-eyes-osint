from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def music_deep_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="music_deep_intel: no handle")

    findings: list[Finding] = []

    try:
        resp = await client.get(
            f"https://soundcloud.com/oembed?url=https://soundcloud.com/{handle}&format=json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            data = resp.json()
            title = data.get("title", "")
            author = data.get("author_name", "")
            name = author or title
            if name and len(name) > 2:
                findings.append(Finding(
                    kind="identity", source="music_deep_intel",
                    title=f"SoundCloud: @{handle} → {name}",
                    url=f"https://soundcloud.com/{handle}",
                    snippet=f"SoundCloud: name={name}",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "soundcloud", "value": handle, "real_name": name},
                ))
    except Exception:
        pass

    try:
        resp2 = await client.get(
            f"https://{handle}.bandcamp.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp2.status_code == 200:
            html2 = resp2.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                name2 = re.sub(r"\s*[-–|]\s*Bandcamp.*$", "", m2.group(1), flags=re.IGNORECASE).strip()
                if name2 and "bandcamp" not in name2.lower() and len(name2) > 2:
                    findings.append(Finding(
                        kind="identity", source="music_deep_intel",
                        title=f"Bandcamp: @{handle} → {name2}",
                        url=f"https://{handle}.bandcamp.com",
                        snippet=f"Bandcamp: name={name2}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "bandcamp", "value": handle, "real_name": name2},
                    ))
    except Exception:
        pass

    try:
        resp3 = await client.get(
            f"https://www.mixcloud.com/{handle}/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp3.status_code == 200:
            html3 = resp3.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            if m3:
                name3 = re.sub(r"\s*[|\-–]\s*Mixcloud.*$", "", m3.group(1), flags=re.IGNORECASE).strip()
                if name3 and "mixcloud" not in name3.lower() and len(name3) > 2:
                    findings.append(Finding(
                        kind="identity", source="music_deep_intel",
                        title=f"Mixcloud: @{handle} → {name3}",
                        url=f"https://www.mixcloud.com/{handle}/",
                        snippet=f"Mixcloud: name={name3}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "mixcloud", "value": handle, "real_name": name3},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"music_deep_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
