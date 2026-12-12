"""Newsletter and email publishing platform intelligence.

Newsletters expose real identity — writers publish under their real names.

Sources:
  1. Substack (keyless! — real name!):
     GET https://{handle}.substack.com
     og:title: "{Full Name} | Substack" ← REAL NAME!
     og:description: bio

  2. Ghost (keyless! — real name!):
     GET https://{handle}.ghost.io
     og:title: "{Full Name}'s Newsletter" ← REAL NAME!

  3. Revue (Twitter Newsletters — SHUT DOWN in 2023) — SKIP

  4. ConvertKit (by Kit — requires auth) — SKIP

  5. Beehiiv (keyless! — real name!):
     GET https://{handle}.beehiiv.com
     og:title: "{Full Name}'s Newsletter by Beehiiv" ← REAL NAME!

  6. Buttondown (keyless! — real name!):
     GET https://buttondown.email/{handle}
     og:title: "{Full Name} - Buttondown" ← REAL NAME!

  7. Lemonade (keyless!):
     GET https://{handle}.lemonade.social

  8. HEY World (keyless!):
     GET https://world.hey.com/{handle}
     og:title: "{Full Name}'s HEY World" ← REAL NAME!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def newsletter_platform_intel(client: Client, seed: str) -> ModuleResult:
    """Newsletter platform intel: Substack (real name!), Beehiiv (real name!), HEY World (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="newsletter_platform_intel: no handle")

    findings: list[Finding] = []

    # 1. Substack (real name!)
    try:
        ss_resp = await client.get(
            "https://" + handle + ".substack.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ss_resp.status_code == 200:
            html = ss_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ss_name = re.sub(r'\s*\|\s*Substack.*$', '', og_title, flags=re.IGNORECASE).strip()

            if ss_name and ss_name.lower() != handle.lower() and "substack" not in ss_name.lower():
                findings.append(Finding(
                    kind="identity", source="newsletter_platform_intel",
                    title="Substack: @" + handle + " → " + ss_name,
                    url="https://" + handle + ".substack.com",
                    snippet="Substack newsletter: handle=" + handle + " name=" + ss_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "substack",
                          "value": handle, "real_name": ss_name},
                ))
    except Exception:
        pass

    # 2. Beehiiv (real name!)
    try:
        bh_resp = await client.get(
            "https://" + handle + ".beehiiv.com",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bh_resp.status_code == 200:
            html2 = bh_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            bh_name = re.sub(r"[‘’']\s*s Newsletter.*$", '', og_title2, flags=re.IGNORECASE).strip()
            bh_name = re.sub(r'\s*[-–]\s*beehiiv.*$', '', bh_name, flags=re.IGNORECASE).strip()

            if bh_name and bh_name.lower() != handle.lower() and "beehiiv" not in bh_name.lower():
                findings.append(Finding(
                    kind="identity", source="newsletter_platform_intel",
                    title="Beehiiv: @" + handle + " → " + bh_name,
                    url="https://" + handle + ".beehiiv.com",
                    snippet="Beehiiv newsletter: handle=" + handle + " name=" + bh_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "beehiiv",
                          "value": handle, "real_name": bh_name},
                ))
    except Exception:
        pass

    # 3. HEY World by Basecamp (real name!)
    try:
        hw_resp = await client.get(
            "https://world.hey.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hw_resp.status_code == 200:
            html3 = hw_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            hw_name = re.sub(r"[‘’']\s*s\s+HEY\s+World.*$", '', og_title3, flags=re.IGNORECASE).strip()
            hw_name = re.sub(r'\s*[-–]\s*HEY\s+World.*$', '', hw_name, flags=re.IGNORECASE).strip()

            if hw_name and hw_name.lower() != handle.lower() and "hey" not in hw_name.lower():
                findings.append(Finding(
                    kind="identity", source="newsletter_platform_intel",
                    title="HEY World: @" + handle + " → " + hw_name,
                    url="https://world.hey.com/" + handle,
                    snippet="HEY World: handle=" + handle + " name=" + hw_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "hey_world",
                          "value": handle, "real_name": hw_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="newsletter_platform_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
