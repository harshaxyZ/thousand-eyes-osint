"""Document sharing platform intelligence.

Professionals sharing documents often reveal real names and organizations.

Sources:
  1. SlideShare (keyless!):
     GET https://www.slideshare.net/{handle}
     og:title: "{Full Name} - SlideShare" ← REAL NAME!

  2. Scribd (keyless!):
     GET https://www.scribd.com/{handle}
     og:title: "{Full Name} | Scribd" or "{handle} | Scribd"

  3. Issuu (keyless!):
     GET https://issuu.com/{handle}
     og:title: "{Full Name} on Issuu" ← REAL NAME!

  4. Speaker Deck (keyless!):
     GET https://speakerdeck.com/{handle}
     og:title: "{Full Name} on Speaker Deck" ← REAL NAME!

STRATEGY: SlideShare + Issuu + Speaker Deck all reveal real names from og:title
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def document_sharing_intel(client: Client, seed: str) -> ModuleResult:
    """Document sharing intel: SlideShare (real name!), Scribd, Issuu (real name!), Speakerdeck (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="document_sharing_intel: no handle")

    findings: list[Finding] = []

    # 1. SlideShare (real name!)
    try:
        ss_resp = await client.get(
            "https://www.slideshare.net/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ss_resp.status_code == 200:
            html = ss_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            # Format: "{Full Name} - SlideShare"
            ss_name = re.sub(r'\s*[-–]\s*SlideShare.*$', '', og_title, flags=re.IGNORECASE).strip()

            if ss_name and ss_name.lower() != handle.lower() and "slideshare" not in ss_name.lower():
                findings.append(Finding(
                    kind="identity", source="document_sharing_intel",
                    title="SlideShare: @" + handle + " → " + ss_name,
                    url="https://www.slideshare.net/" + handle,
                    snippet="SlideShare: handle=" + handle + " name=" + ss_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "slideshare",
                          "value": handle,
                          "real_name": ss_name},
                ))
    except Exception:
        pass

    # 2. Scribd
    try:
        sc_resp = await client.get(
            "https://www.scribd.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sc_resp.status_code == 200:
            html2 = sc_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            sc_name = re.sub(r'\s*\|\s*Scribd.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sc_name and sc_name.lower() != handle.lower() and "scribd" not in sc_name.lower():
                findings.append(Finding(
                    kind="identity", source="document_sharing_intel",
                    title="Scribd: @" + handle + " → " + sc_name,
                    url="https://www.scribd.com/" + handle,
                    snippet="Scribd: handle=" + handle + " name=" + sc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "scribd",
                          "value": handle,
                          "real_name": sc_name},
                ))
    except Exception:
        pass

    # 3. Issuu (real name!)
    try:
        is_resp = await client.get(
            "https://issuu.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if is_resp.status_code == 200:
            html3 = is_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            # Format: "{Full Name} on Issuu"
            is_name = re.sub(r'\s+on\s+Issuu.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if is_name and is_name.lower() != handle.lower() and "issuu" not in is_name.lower():
                findings.append(Finding(
                    kind="identity", source="document_sharing_intel",
                    title="Issuu: @" + handle + " → " + is_name,
                    url="https://issuu.com/" + handle,
                    snippet="Issuu: handle=" + handle + " name=" + is_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "issuu",
                          "value": handle,
                          "real_name": is_name},
                ))
    except Exception:
        pass

    # 4. Speaker Deck (real name!)
    try:
        sd_resp = await client.get(
            "https://speakerdeck.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sd_resp.status_code == 200:
            html4 = sd_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            # Format: "{Full Name} on Speaker Deck"
            sd_name = re.sub(r'\s+on\s+Speaker Deck.*$', '', og_title4, flags=re.IGNORECASE).strip()

            if sd_name and sd_name.lower() != handle.lower() and "speaker deck" not in sd_name.lower():
                findings.append(Finding(
                    kind="identity", source="document_sharing_intel",
                    title="SpeakerDeck: @" + handle + " → " + sd_name,
                    url="https://speakerdeck.com/" + handle,
                    snippet="SpeakerDeck: handle=" + handle + " name=" + sd_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "speakerdeck",
                          "value": handle,
                          "real_name": sd_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="document_sharing_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
