"""Document and file hosting intelligence.

Authors of documents expose real identity through metadata and authorship.

Sources:
  1. Scribd (keyless!):
     GET https://www.scribd.com/{handle}
     og:title: "{Full Name} | Scribd" ← REAL NAME!
     Shows: documents uploaded, followers

  2. SlideShare (keyless! — already in career_intel.py) — SKIP

  3. Speakerdeck (keyless! — already in career_intel.py) — SKIP

  4. Google Drive (requires auth) — SKIP

  5. Dropbox (requires auth) — SKIP

  6. Figma (keyless!):
     GET https://www.figma.com/@{handle}
     og:title: "{Full Name} - Figma" ← REAL NAME!
     Shows: designs, followers

  7. Canva (keyless!):
     GET https://www.canva.com/{handle}
     og:title: "{handle}'s Canva profile" (not real name usually)

  8. Notion (keyless!):
     GET https://www.notion.so/{handle}
     Requires specific page URL

  9. GitBook (keyless!):
     GET https://{handle}.gitbook.io
     og:title: "{Full Name}'s GitBook" ← REAL NAME!

  10. Docusign (requires auth) — SKIP

  11. ResearchGate (keyless! — already in regional_social_intel.py) — SKIP

  12. Zenodo (keyless!):
       GET https://zenodo.org/api/records?q=creators.name:{handle}&status=published&size=5
       Returns: open science publications with real author name!

  13. OSF (Open Science Framework — keyless!):
       GET https://api.osf.io/v2/users/{handle}/
       Returns: { attributes: { full_name, ... } }
       Real name!

  14. GitHub (gists — keyless! — already covered) — SKIP

  15. Pastesbin / Pastebin (keyless!):
       GET https://pastebin.com/u/{handle}
       og:title: "{handle} - Pastebin.com" (not real name usually)
       But: pastes may contain email/name in content

STRATEGY: Scribd (real name!), Figma (real name!), OSF API (real name!), Zenodo (real name!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def document_intel(client: Client, seed: str) -> ModuleResult:
    """Document intel: Scribd (real name!), Figma (real name!), OSF API (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="document_intel: no handle")

    findings: list[Finding] = []

    # 1. Scribd (real name!)
    try:
        sc_resp = await client.get(
            "https://www.scribd.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sc_resp.status_code == 200:
            html = sc_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            sc_name = re.sub(r'\s*\|\s*Scribd.*$', '', og_title, flags=re.IGNORECASE).strip()

            if sc_name and sc_name.lower() != handle.lower() and "scribd" not in sc_name.lower():
                findings.append(Finding(
                    kind="identity", source="document_intel",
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

    # 2. Figma (real name + portfolio!)
    try:
        fi_resp = await client.get(
            "https://www.figma.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fi_resp.status_code == 200:
            html2 = fi_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            fi_name = re.sub(r'\s*[-–]\s*Figma.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if fi_name and fi_name.lower() != handle.lower() and "figma" not in fi_name.lower():
                findings.append(Finding(
                    kind="identity", source="document_intel",
                    title="Figma: @" + handle + " → " + fi_name,
                    url="https://www.figma.com/@" + handle,
                    snippet="Figma: handle=" + handle + " name=" + fi_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "figma",
                          "value": handle,
                          "real_name": fi_name},
                ))
    except Exception:
        pass

    # 3. OSF (Open Science Framework — keyless! real name!)
    try:
        osf_data: Any = await client.get_json(
            "https://api.osf.io/v2/users/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(osf_data, dict):
            attrs = (osf_data.get("data") or {}).get("attributes") or {}
            osf_name = attrs.get("full_name") or ""
            osf_location = attrs.get("location") or ""
            osf_bio = attrs.get("about_me") or ""

            if osf_name and osf_name.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="document_intel",
                    title="OSF: @" + handle + " → " + osf_name
                          + (" (" + osf_location + ")" if osf_location else ""),
                    url="https://osf.io/" + handle + "/",
                    snippet="OSF: handle=" + handle
                            + " name=" + osf_name
                            + (" location=" + osf_location if osf_location else "")
                            + (" bio=" + osf_bio[:40] if osf_bio else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity", "platform": "osf",
                          "value": handle,
                          "real_name": osf_name,
                          "location": osf_location},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="document_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
