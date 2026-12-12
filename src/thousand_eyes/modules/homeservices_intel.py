"""Home services, real estate, and property intelligence.

Real estate professionals and home service providers expose real names.

Sources:
  1. Realtor.com (keyless! — real name!):
     GET https://www.realtor.com/realestateagents/{handle}
     og:title: "{Full Name} - Realtor.com" ← REAL NAME!
     Shows: location, listings, reviews
  2. Zillow (keyless! — real name!):
     GET https://www.zillow.com/agent-profile/{handle}
     og:title: "{Full Name} | Zillow" ← REAL NAME!
     Shows: listings, reviews, company
  3. Trulia (keyless!):
     GET https://www.trulia.com/agents/{handle}
  4. Homes.com (keyless!):
     Not profile-based by username
  5. Redfin (keyless!):
     Not profile-based by username
  6. HomeAdvisor / Angi (keyless! — real name!):
     GET https://www.angi.com/companylist/{handle}
  7. Porch (keyless! — real name!):
     GET https://porch.com/pros/{handle}
     og:title: "{Full Name} - Porch" ← REAL NAME!
  8. Houzz Pro (covered already)
  9. Buildium (property mgmt — not public by handle)
  10. Rentec Direct (not public by handle)
  11. VRBO (keyless! — real name!):
       GET https://www.vrbo.com/owner/{handle}
       Real name + location sometimes
  12. Airbnb (keyless! — real name!):
       GET https://www.airbnb.com/users/show/{handle}
       Requires numeric user ID
  13. Booking.com (keyless!):
       Not profile-based by username
  14. BiggerPockets (keyless! — real name!):
       GET https://www.biggerpockets.com/users/{handle}
       og:title: "{Full Name} - BiggerPockets" ← REAL NAME!
       Shows: investments, location, net worth sometimes!

STRATEGY: Zillow agent (real name + listings!), BiggerPockets (real name + investments!), Realtor.com
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def homeservices_intel(client: Client, seed: str) -> ModuleResult:
    """Home services intel: Zillow (real name!), BiggerPockets (real name!), Realtor.com."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="homeservices_intel: no handle")

    findings: list[Finding] = []

    # 1. Zillow agent (real name + listings!)
    try:
        zl_resp = await client.get(
            "https://www.zillow.com/agent-profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if zl_resp.status_code == 200:
            html = zl_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            zl_name = re.sub(r'\s*\|\s*Zillow.*$', '', og_title, flags=re.IGNORECASE).strip()

            if zl_name and zl_name.lower() != handle.lower() and "zillow" not in zl_name.lower():
                findings.append(Finding(
                    kind="identity", source="homeservices_intel",
                    title="Zillow: @" + handle + " → " + zl_name,
                    url="https://www.zillow.com/agent-profile/" + handle,
                    snippet="Zillow: handle=" + handle + " name=" + zl_name + " [real estate agent]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "zillow",
                          "value": handle, "real_name": zl_name},
                ))
    except Exception:
        pass

    # 2. BiggerPockets (real name + investments!)
    try:
        bp_resp = await client.get(
            "https://www.biggerpockets.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bp_resp.status_code == 200:
            html2 = bp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            bp_name = re.sub(r'\s*[-–]\s*BiggerPockets.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if bp_name and bp_name.lower() != handle.lower() and "biggerpockets" not in bp_name.lower():
                findings.append(Finding(
                    kind="identity", source="homeservices_intel",
                    title="BiggerPockets: @" + handle + " → " + bp_name,
                    url="https://www.biggerpockets.com/users/" + handle,
                    snippet="BiggerPockets: handle=" + handle + " name=" + bp_name + " [real estate investor]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "biggerpockets",
                          "value": handle, "real_name": bp_name},
                ))
    except Exception:
        pass

    # 3. Realtor.com agent (real name!)
    try:
        rc_resp = await client.get(
            "https://www.realtor.com/realestateagents/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rc_resp.status_code == 200:
            html3 = rc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            rc_name = re.sub(r'\s*[-–]\s*Realtor\.com.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if rc_name and rc_name.lower() != handle.lower() and "realtor" not in rc_name.lower():
                findings.append(Finding(
                    kind="identity", source="homeservices_intel",
                    title="Realtor.com: @" + handle + " → " + rc_name,
                    url="https://www.realtor.com/realestateagents/" + handle,
                    snippet="Realtor.com: handle=" + handle + " name=" + rc_name + " [agent + listings]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "realtor_com",
                          "value": handle, "real_name": rc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="homeservices_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
