"""Alternative video and streaming platform intelligence."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
    return m.group(1).strip() if m else ""


async def video_alt_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="video_alt_intel: no handle")
    findings: list[Finding] = []

    checks = [
        ("https://kick.com/" + handle, r"\s*-\s*Kick.*$", "kick", "Kick", "[live streaming + followers]"),
        ("https://odysee.com/@" + handle, r"\s*-\s*Odysee.*$", "odysee", "Odysee", "[decentralized video]"),
        ("https://www.bitchute.com/channel/" + handle + "/", r"\s*-\s*BitChute.*$", "bitchute", "BitChute", "[video channel]"),
        ("https://rumble.com/c/" + handle, r"\s*-\s*Rumble.*$", "rumble", "Rumble", "[video + subscribers]"),
    ]
    for url, pattern, platform, label, context in checks:
        try:
            r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                name = re.sub(pattern, "", _og(r.text), flags=re.I).strip()
                if name and name.lower() != handle.lower() and platform not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="video_alt_intel",
                        title=label + ": @" + handle + " → " + name,
                        url=url,
                        snippet=label + ": handle=" + handle + " name=" + name + " " + context,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="video_alt_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
