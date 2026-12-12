from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def video_streaming_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="video_streaming_intel: no handle")
    findings: list[Finding] = []

    # Rumble
    try:
        resp = await client.get(
            f"https://rumble.com/c/{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if resp.status_code == 200:
            html = resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*Rumble.*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "rumble" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="video_streaming_intel",
                        title=f"Rumble: @{handle} → {name}",
                        url=f"https://rumble.com/c/{handle}",
                        snippet=f"Rumble channel: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "rumble", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Odysee / LBRY
    try:
        od_resp = await client.get(
            f"https://odysee.com/@{handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if od_resp.status_code == 200:
            html2 = od_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            if m2:
                od_name = re.sub(r'\s*[-–|]\s*Odysee.*$', '', m2.group(1), flags=re.IGNORECASE).strip()
                if od_name and len(od_name) > 2 and "odysee" not in od_name.lower():
                    findings.append(Finding(
                        kind="identity", source="video_streaming_intel",
                        title=f"Odysee: @{handle} → {od_name}",
                        url=f"https://odysee.com/@{handle}",
                        snippet=f"Odysee: name={od_name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "odysee", "value": handle, "real_name": od_name},
                    ))
    except Exception:
        pass

    # PeerTube (FramaTube instance)
    try:
        pt_resp = await client.get(
            f"https://framatube.org/accounts/{handle}",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        )
        if pt_resp.status_code == 200:
            pt_data = pt_resp.json()
            pt_name = pt_data.get("displayName") or pt_data.get("name") or ""
            if pt_name and pt_name.lower() != handle.lower() and len(pt_name) > 2:
                findings.append(Finding(
                    kind="identity", source="video_streaming_intel",
                    title=f"PeerTube: @{handle} → {pt_name}",
                    url=f"https://framatube.org/accounts/{handle}",
                    snippet=f"PeerTube: name={pt_name}",
                    evidence="api_keyed", tier=1,
                    data={"class": "identity", "platform": "peertube", "value": handle, "real_name": pt_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"video_streaming_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
