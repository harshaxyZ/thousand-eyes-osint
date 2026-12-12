"""Review and rating platform intelligence — G2, Trustpilot, Google Reviews.

Reviewers on platforms often use real names (required by platform policies).

Sources:
  1. Trustpilot (keyless!):
     GET https://www.trustpilot.com/users/{handle}
     og:title: "{Full Name} - Trustpilot" ← REAL NAME!
     Shows review count + which companies reviewed

  2. G2 (B2B software reviews — keyless!):
     GET https://www.g2.com/users/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     Reveals what software products the person uses (industry intel!)

  3. Capterra (B2B reviews — keyless!):
     Reviewer profiles not publicly linkable by handle

  4. GetApp / Software Advice:
     Not easily searchable

  5. Amazon profile (keyless!):
     GET https://www.amazon.com/profile/{handle}
     og:title: "{handle}'s profile" (usually not real name)
     But: reviewer name + location visible in review pages

  6. Yelp (keyless!):
     Reviewer profiles are complex

  7. Glassdoor (company reviews — keyless!):
     Employee reviews sometimes have location

  8. SiteJabber (keyless!):
     GET https://www.sitejabber.com/reviews/{domain}
     Reviewer profiles visible

  9. App Store / Google Play reviewer profiles:
     Not publicly accessible via URL

  10. TripAdvisor (reviewer profile — already in location_intel.py):
       Already covered

STRATEGY: Trustpilot (real name!), G2 (real name + industry intel from product reviews!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def review_intel(client: Client, seed: str) -> ModuleResult:
    """Review intel: Trustpilot (real name!), G2 (real name + product usage = industry intel!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="review_intel: no handle")

    findings: list[Finding] = []

    # 1. Trustpilot profile (real name!)
    try:
        tp_resp = await client.get(
            "https://www.trustpilot.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tp_resp.status_code == 200:
            html = tp_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            tp_name = re.sub(r'\s*[-–]\s*Trustpilot.*$', '', og_title, flags=re.IGNORECASE).strip()

            # Location
            loc_m = re.search(r'"locality"\s*:\s*"([^"]+)"', html)
            country_m = re.search(r'"country-name"\s*:\s*"([^"]+)"', html)
            location = (loc_m.group(1) if loc_m else "") + (", " + country_m.group(1) if country_m else "")

            if tp_name and tp_name.lower() != handle.lower() and "trustpilot" not in tp_name.lower():
                findings.append(Finding(
                    kind="identity", source="review_intel",
                    title="Trustpilot: @" + handle + " → " + tp_name
                          + (" (" + location + ")" if location.strip(", ") else ""),
                    url="https://www.trustpilot.com/users/" + handle,
                    snippet="Trustpilot: handle=" + handle
                            + " name=" + tp_name
                            + (" location=" + location.strip(", ") if location.strip(", ") else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "trustpilot",
                          "value": handle,
                          "real_name": tp_name},
                ))
    except Exception:
        pass

    # 2. G2 user profile (real name + product usage intel!)
    try:
        g2_resp = await client.get(
            "https://www.g2.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if g2_resp.status_code == 200:
            html2 = g2_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            og_desc2 = og_desc_m2.group(1).strip() if og_desc_m2 else ""

            g2_name = re.sub(r'\s*[-–|]\s*(G2)?.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if g2_name and g2_name.lower() != handle.lower() and "g2" not in g2_name.lower():
                findings.append(Finding(
                    kind="identity", source="review_intel",
                    title="G2: @" + handle + " → " + g2_name,
                    url="https://www.g2.com/users/" + handle,
                    snippet="G2: handle=" + handle
                            + " name=" + g2_name
                            + (" desc=" + og_desc2[:50] if og_desc2 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "g2",
                          "value": handle,
                          "real_name": g2_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="review_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
