"""Maker tools, nocode, and automation platform intelligence.

Makers and builders expose real identities through tool-building platforms.

Sources:
  1. Zapier (keyless!):
     Not profile-based by standard username
  2. Make / Integromat (keyless!):
     Not profile-based
  3. Bubble.io (keyless! — real name!):
     GET https://bubble.io/user/{handle}
     og:title: "{Full Name} - Bubble" ← REAL NAME!
     Shows: nocode apps built, real name!
  4. Webflow (keyless! — real name!):
     GET https://webflow.com/@{handle}
     og:title: "{Full Name} - Webflow" ← REAL NAME!
     Shows: web designer, templates, real name!
  5. Glide (keyless!):
     Not profile-based
  6. AppSheet (keyless!):
     Not profile-based
  7. Airtable (keyless!):
     Not profile-based
  8. Notion (keyless! — real name!):
     GET https://www.notion.so/@{handle}
     og:title: "{Full Name} - Notion" ← REAL NAME!
  9. Softr (keyless!):
     Not profile-based
  10. Carrd (keyless! — real name!):
       GET https://{handle}.carrd.co
       og:title: "{Full Name}" ← REAL NAME!
       Shows: personal landing page!
  11. Linktree (keyless! — real name!):
       GET https://linktr.ee/{handle}
       og:title: "{Full Name} - Linktree" ← REAL NAME!
       Shows: links to all social profiles!
  12. Beacons.ai (keyless! — real name!):
       GET https://beacons.ai/{handle}
       og:title: "{Full Name} - Beacons" ← REAL NAME!
       Shows: creator links + all socials!
  13. Bio.link (keyless! — real name!):
       GET https://bio.link/{handle}
       og:title: "{Full Name} - bio.link" ← REAL NAME!
  14. Lnk.bio (keyless! — real name!):
       GET https://lnk.bio/{handle}
       og:title: "{Full Name} - lnk.bio" ← REAL NAME!

STRATEGY: Linktree (real name + ALL socials!), Beacons.ai (real name!), Webflow (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def maker_tools_intel(client: Client, seed: str) -> ModuleResult:
    """Maker tools intel: Linktree (real name + all socials!), Beacons.ai, Webflow."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="maker_tools_intel: no handle")

    findings: list[Finding] = []

    # 1. Linktree (GOLD: real name + all social links!)
    try:
        lt_resp = await client.get(
            "https://linktr.ee/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lt_resp.status_code == 200:
            html = lt_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            lt_name = re.sub(r'\s*[-–]\s*Linktree.*$', '', og_title, flags=re.IGNORECASE).strip()
            lt_name = re.sub(r'\s*\|\s*Linktree.*$', '', lt_name, flags=re.IGNORECASE).strip()

            if lt_name and lt_name.lower() != handle.lower() and "linktree" not in lt_name.lower():
                findings.append(Finding(
                    kind="identity", source="maker_tools_intel",
                    title="Linktree: @" + handle + " → " + lt_name,
                    url="https://linktr.ee/" + handle,
                    snippet="Linktree: handle=" + handle + " name=" + lt_name + " [all social links exposed!]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "linktree",
                          "value": handle, "real_name": lt_name},
                ))
    except Exception:
        pass

    # 2. Beacons.ai (real name + creator links!)
    try:
        ba_resp = await client.get(
            "https://beacons.ai/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ba_resp.status_code == 200:
            html2 = ba_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ba_name = re.sub(r'\s*[-–]\s*Beacons.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ba_name and ba_name.lower() != handle.lower() and "beacons" not in ba_name.lower():
                findings.append(Finding(
                    kind="identity", source="maker_tools_intel",
                    title="Beacons.ai: @" + handle + " → " + ba_name,
                    url="https://beacons.ai/" + handle,
                    snippet="Beacons.ai: handle=" + handle + " name=" + ba_name + " [creator links + socials]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "beacons_ai",
                          "value": handle, "real_name": ba_name},
                ))
    except Exception:
        pass

    # 3. Webflow (web designer — real name!)
    try:
        wf_resp = await client.get(
            "https://webflow.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wf_resp.status_code == 200:
            html3 = wf_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            wf_name = re.sub(r'\s*[-–]\s*Webflow.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if wf_name and wf_name.lower() != handle.lower() and "webflow" not in wf_name.lower():
                findings.append(Finding(
                    kind="identity", source="maker_tools_intel",
                    title="Webflow: @" + handle + " → " + wf_name,
                    url="https://webflow.com/@" + handle,
                    snippet="Webflow: handle=" + handle + " name=" + wf_name + " [nocode web designer]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "webflow",
                          "value": handle, "real_name": wf_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="maker_tools_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
