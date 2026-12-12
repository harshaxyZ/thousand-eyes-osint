"""Real-world identity verification and professional registry intelligence.

Professional registries expose credentials, real names, and licenses.

Sources:
  1. ORCID (already in orcid arm) — SKIP
  2. LinkedIn (requires auth for full data) — SKIP
  3. Xing (European LinkedIn — keyless! — real name!):
     GET https://www.xing.com/profile/{handle}
     og:title: "{Full Name} - Xing" ← REAL NAME!
     Shows: job title, company, location
  4. Viadeo (French professional — keyless!):
     Largely defunct
  5. Alignable (small business — keyless! — real name!):
     GET https://www.alignable.com/users/{handle}
     og:title: "{Full Name} - Alignable" ← REAL NAME!
     Shows: business, location
  6. Bark.com (freelancer matching — keyless! — real name!):
     GET https://www.bark.com/en/gb/professional/{handle}
     og:title: "{Full Name} - Bark" ← REAL NAME!
  7. PeoplePerHour (keyless! — real name!):
     GET https://www.peopleperhour.com/freelancer/{handle}
     og:title: "{Full Name} - PeoplePerHour" ← REAL NAME!
     Shows: skills, location, rate
  8. Thumbtack (keyless! — real name!):
     GET https://www.thumbtack.com/profile/{handle}
     og:title: "{Full Name} - Thumbtack" ← REAL NAME!
     Shows: services, reviews, location
  9. Bark pro: See Bark.com above
  10. ServiceWhale (keyless!):
       Not profile-based by username
  11. Houzz Pro (keyless!):
       Same as houzz covered
  12. Alignable business owner (keyless! — real name!):
       See above
  13. Manta (business directory — keyless! — real name!):
       GET https://www.manta.com/c/{handle}
       og:title: "{Full Name} - Manta" ← REAL NAME!
       Shows: business type, location
  14. Angi / HomeAdvisor (keyless! — real name!):
       GET https://www.angi.com/companylist/us/{state}/{handle}.htm
       Requires state + handle in URL

STRATEGY: Xing (real name + job!), PeoplePerHour (real name + rate!), Thumbtack (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def realworld_identity_intel(client: Client, seed: str) -> ModuleResult:
    """Real-world identity: Xing (real name!), PeoplePerHour (real name!), Thumbtack (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="realworld_identity_intel: no handle")

    findings: list[Finding] = []

    # 1. Xing (European LinkedIn — real name + job!)
    try:
        xg_resp = await client.get(
            "https://www.xing.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if xg_resp.status_code == 200:
            html = xg_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            xg_name = re.sub(r'\s*[-–]\s*(?:XING|Xing).*$', '', og_title, flags=re.IGNORECASE).strip()

            if xg_name and xg_name.lower() != handle.lower() and "xing" not in xg_name.lower():
                findings.append(Finding(
                    kind="identity", source="realworld_identity_intel",
                    title="Xing: @" + handle + " → " + xg_name,
                    url="https://www.xing.com/profile/" + handle,
                    snippet="Xing: handle=" + handle + " name=" + xg_name + " [European LinkedIn — job + company]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "xing",
                          "value": handle, "real_name": xg_name},
                ))
    except Exception:
        pass

    # 2. PeoplePerHour (real name + rate!)
    try:
        pp_resp = await client.get(
            "https://www.peopleperhour.com/freelancer/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pp_resp.status_code == 200:
            html2 = pp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            pp_name = re.sub(r'\s*[-–]\s*PeoplePerHour.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if pp_name and pp_name.lower() != handle.lower() and "people" not in pp_name.lower():
                findings.append(Finding(
                    kind="identity", source="realworld_identity_intel",
                    title="PeoplePerHour: @" + handle + " → " + pp_name,
                    url="https://www.peopleperhour.com/freelancer/" + handle,
                    snippet="PeoplePerHour: handle=" + handle + " name=" + pp_name + " [skills + hourly rate]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "peopleperhour",
                          "value": handle, "real_name": pp_name},
                ))
    except Exception:
        pass

    # 3. Thumbtack (real name + services + location!)
    try:
        tt_resp = await client.get(
            "https://www.thumbtack.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tt_resp.status_code == 200:
            html3 = tt_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            tt_name = re.sub(r'\s*[-–]\s*Thumbtack.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if tt_name and tt_name.lower() != handle.lower() and "thumbtack" not in tt_name.lower():
                findings.append(Finding(
                    kind="identity", source="realworld_identity_intel",
                    title="Thumbtack: @" + handle + " → " + tt_name,
                    url="https://www.thumbtack.com/profile/" + handle,
                    snippet="Thumbtack: handle=" + handle + " name=" + tt_name + " [services + reviews]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "thumbtack",
                          "value": handle, "real_name": tt_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="realworld_identity_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
