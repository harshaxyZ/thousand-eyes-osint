"""Conference speaker and event organizer platform intelligence."""
from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


def _og(html: str) -> str:
    m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.I)
    return m.group(1).strip() if m else ""


async def speaker_conference_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="speaker_conference_intel: no handle")
    findings: list[Finding] = []

    checks = [
        ("https://sessionize.com/speaker/" + handle, r"\s*-\s*Sessionize.*$", "sessionize", "Sessionize", "[conference speaker + talks]"),
        ("https://speakerdeck.com/" + handle, r"\s*-\s*Speaker\s*Deck.*$", "speakerdeck", "SpeakerDeck", "[presentations + slides]"),
        ("https://speakerhub.com/speaker/" + handle, r"\s*-\s*SpeakerHub.*$", "speakerhub", "SpeakerHub", "[speaker bio + talks]"),
        ("https://lu.ma/" + handle, r"\s*-\s*Luma.*$", "luma", "Luma", "[event organizer + location!]"),
    ]
    for url, pattern, platform, label, context in checks:
        try:
            r = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200:
                name = re.sub(pattern, "", _og(r.text), flags=re.I).strip()
                if name and name.lower() != handle.lower() and platform not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="speaker_conference_intel",
                        title=label + ": @" + handle + " → " + name,
                        url=url,
                        snippet=label + ": handle=" + handle + " name=" + name + " " + context,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": platform, "value": handle, "real_name": name},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="speaker_conference_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
