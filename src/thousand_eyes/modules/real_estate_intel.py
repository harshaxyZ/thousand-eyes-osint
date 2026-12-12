"""Real estate and property platform intelligence (passive / public only).

Real estate agents and property professionals have public profiles with real names.

Sources:
  1. Zillow (keyless!):
     GET https://www.zillow.com/profile/{handle}
     og:title: "{Full Name} - Zillow Real Estate Agent" ← REAL NAME!
     Shows: listings, reviews, specialties

  2. Realtor.com (keyless!):
     GET https://www.realtor.com/realestateagents/{handle}
     og:title: "{Full Name}, Real Estate Agent - Realtor.com" ← REAL NAME!
     Shows: agency, years of experience, reviews

  3. Redfin (keyless!):
     GET https://www.redfin.com/real-estate-agents/{handle}
     og:title: "{Full Name} | Redfin" ← REAL NAME!
     Shows: homes sold, reviews, locations served
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def real_estate_intel(client: Client, seed: str) -> ModuleResult:
    """Real estate intel: Zillow (real name!), Realtor.com, Redfin agent profiles."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="real_estate_intel: no handle")

    findings: list[Finding] = []

    # 1. Zillow agent profile (real name!)
    try:
        zl_resp = await client.get(
            "https://www.zillow.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if zl_resp.status_code == 200:
            html = zl_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            zl_name = re.sub(r'\s*[-–|,]\s*(?:Zillow|Real Estate Agent|Realtor).*$', '', og_title, flags=re.IGNORECASE).strip()

            if zl_name and zl_name.lower() not in {handle.lower(), "zillow", ""} and "zillow" not in zl_name.lower():
                findings.append(Finding(
                    kind="identity", source="real_estate_intel",
                    title="Zillow: @" + handle + " → " + zl_name,
                    url="https://www.zillow.com/profile/" + handle,
                    snippet="Zillow: handle=" + handle + " name=" + zl_name + " [real estate agent]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "zillow",
                          "value": handle, "real_name": zl_name},
                ))
    except Exception:
        pass

    # 2. Realtor.com agent profile
    try:
        rc_resp = await client.get(
            "https://www.realtor.com/realestateagents/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rc_resp.status_code == 200:
            html2 = rc_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            rc_name = re.sub(r'\s*[-–|,]\s*(?:Realtor\.com|Real Estate Agent|Realty).*$', '', og_title2, flags=re.IGNORECASE).strip()

            if rc_name and rc_name.lower() not in {handle.lower(), "realtor", "realtor.com", ""} and "realtor" not in rc_name.lower():
                findings.append(Finding(
                    kind="identity", source="real_estate_intel",
                    title="Realtor.com: @" + handle + " → " + rc_name,
                    url="https://www.realtor.com/realestateagents/" + handle,
                    snippet="Realtor.com: handle=" + handle + " name=" + rc_name + " [licensed real estate agent]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "realtor_com",
                          "value": handle, "real_name": rc_name},
                ))
    except Exception:
        pass

    # 3. Redfin agent profile
    try:
        rf_resp = await client.get(
            "https://www.redfin.com/real-estate-agents/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rf_resp.status_code == 200:
            html3 = rf_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            rf_name = re.sub(r'\s*[-–|]\s*Redfin.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if rf_name and rf_name.lower() not in {handle.lower(), "redfin", ""} and "redfin" not in rf_name.lower():
                findings.append(Finding(
                    kind="identity", source="real_estate_intel",
                    title="Redfin: @" + handle + " → " + rf_name,
                    url="https://www.redfin.com/real-estate-agents/" + handle,
                    snippet="Redfin: handle=" + handle + " name=" + rf_name + " [real estate agent]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "redfin",
                          "value": handle, "real_name": rf_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="real_estate_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
