"""Professional networking platform intelligence — AngelList/Wellfound, Crunchbase, Xing, Viadeo.

Business-focused social networks often require real names and employer information.
This module extracts real names and company info from professional networking profiles.

Sources (all keyless):
  1. AngelList / Wellfound (keyless!):
     GET https://angel.co/{handle}
     og:title: "{Name} - Wellfound" ← REAL NAME + startup context!

  2. Crunchbase person profile (keyless!):
     GET https://www.crunchbase.com/person/{handle}
     og:title: "{Name} | Crunchbase" ← REAL NAME + company info!

  3. Xing (German professional network, keyless!):
     GET https://www.xing.com/profile/{handle}
     og:title: "{Name}" ← REAL NAME!
     Shows: job title, company, location

  4. Viadeo (French professional network, keyless!):
     GET https://www.viadeo.com/p/{handle}
     og:title: "{Name}" ← REAL NAME!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def professional_networking_intel(client: Client, seed: str) -> ModuleResult:
    """Professional networking intel: Wellfound (name!), Crunchbase (name!), Xing (name!), Viadeo."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="professional_networking_intel: no handle")

    findings: list[Finding] = []

    # 1. AngelList / Wellfound
    try:
        al_resp = await client.get(
            "https://angel.co/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if al_resp.status_code == 200:
            html = al_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og = m.group(1).strip() if m else ""
            # Format: "{Name} - Wellfound" or "{Name} (@handle) - Wellfound"
            name = re.sub(r'\s*[-–]\s*Wellfound.*$', '', og, flags=re.IGNORECASE).strip()
            name = re.sub(r'\s*\(@[^)]+\)\s*$', '', name).strip()
            # Extract headline/company from og:description
            dm = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc = dm.group(1).strip() if dm else ""
            company_m = re.search(r'(?:at|@)\s+([A-Z][A-Za-z0-9 &.,]+?)(?:\s*[,|•·]|$)', desc)
            company = company_m.group(1).strip() if company_m else ""
            if name and "wellfound" not in name.lower() and "angellist" not in name.lower() \
                    and name.lower() != handle and len(name) > 2:
                findings.append(Finding(
                    kind="identity", source="professional_networking_intel",
                    title="Wellfound: @" + handle + " → " + name
                          + (" @ " + company if company else ""),
                    url="https://angel.co/" + handle,
                    snippet="Wellfound: handle=" + handle + " name=" + name
                            + (" company=" + company if company else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "wellfound",
                          "value": handle, "real_name": name,
                          "employer": company},
                ))
    except Exception:
        pass

    # 2. Crunchbase person profile
    try:
        cb_resp = await client.get(
            "https://www.crunchbase.com/person/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cb_resp.status_code == 200:
            html2 = cb_resp.text
            m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og2 = m2.group(1).strip() if m2 else ""
            # Format: "{Name} | Crunchbase"
            name2 = re.sub(r'\s*\|\s*Crunchbase.*$', '', og2, flags=re.IGNORECASE).strip()
            dm2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            desc2 = dm2.group(1).strip() if dm2 else ""
            # Crunchbase descriptions often start with job title
            title_m = re.search(r'^([A-Z][^.]{3,50}?)(?:\s+at\s+|\s*[|,])', desc2)
            job_title = title_m.group(1).strip() if title_m else ""
            if name2 and "crunchbase" not in name2.lower() and name2.lower() != handle and len(name2) > 2:
                findings.append(Finding(
                    kind="identity", source="professional_networking_intel",
                    title="Crunchbase: @" + handle + " → " + name2
                          + (" (" + job_title + ")" if job_title else ""),
                    url="https://www.crunchbase.com/person/" + handle,
                    snippet="Crunchbase: handle=" + handle + " name=" + name2
                            + (" title=" + job_title if job_title else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "crunchbase",
                          "value": handle, "real_name": name2,
                          "job_title": job_title},
                ))
    except Exception:
        pass

    # 3. Xing (German professional network)
    try:
        xing_resp = await client.get(
            "https://www.xing.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if xing_resp.status_code == 200:
            html3 = xing_resp.text
            m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og3 = m3.group(1).strip() if m3 else ""
            name3 = re.sub(r'\s*[-–|]\s*XING.*$', '', og3, flags=re.IGNORECASE).strip()
            name3 = re.sub(r'\s*[-–|]\s*Xing.*$', '', name3, flags=re.IGNORECASE).strip()
            # Company from description
            dm3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            desc3 = dm3.group(1).strip() if dm3 else ""
            company3_m = re.search(r'(?:at|bei)\s+([A-Z][A-Za-z0-9 &.,\-]+?)(?:\s*[,|•]|$)', desc3)
            company3 = company3_m.group(1).strip() if company3_m else ""
            if name3 and "xing" not in name3.lower() and name3.lower() != handle and len(name3) > 2:
                findings.append(Finding(
                    kind="identity", source="professional_networking_intel",
                    title="Xing: @" + handle + " → " + name3
                          + (" @ " + company3 if company3 else ""),
                    url="https://www.xing.com/profile/" + handle,
                    snippet="Xing: handle=" + handle + " name=" + name3
                            + (" company=" + company3 if company3 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "xing",
                          "value": handle, "real_name": name3,
                          "employer": company3},
                ))
    except Exception:
        pass

    # 4. Viadeo (French professional network)
    try:
        vi_resp = await client.get(
            "https://www.viadeo.com/p/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vi_resp.status_code == 200:
            html4 = vi_resp.text
            m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og4 = m4.group(1).strip() if m4 else ""
            name4 = re.sub(r'\s*[-–|]\s*Viadeo.*$', '', og4, flags=re.IGNORECASE).strip()
            if name4 and "viadeo" not in name4.lower() and name4.lower() != handle and len(name4) > 2:
                findings.append(Finding(
                    kind="identity", source="professional_networking_intel",
                    title="Viadeo: @" + handle + " → " + name4,
                    url="https://www.viadeo.com/p/" + handle,
                    snippet="Viadeo: handle=" + handle + " name=" + name4,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "viadeo",
                          "value": handle, "real_name": name4},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="professional_networking_intel: no professional profiles found for @" + handle)
    return ModuleResult(findings=findings)
