"""Mental health, wellness, and therapy platform intelligence.

Mental health advocates and wellness professionals expose real identities.

Sources:
  1. BetterHelp (keyless! — real name!):
     GET https://www.betterhelp.com/therapist/{handle}
     og:title: "{Full Name} - BetterHelp" ← REAL NAME!
     Shows: specializations, education, years experience
  2. Talkspace (keyless! — real name!):
     Not profile-based by username
  3. Psychology Today (keyless! — real name!):
     GET https://www.psychologytoday.com/us/therapists/{handle}
     og:title: "{Full Name} | Psychology Today" ← REAL NAME!
     Shows: specializations, location, insurance
  4. GoodTherapy (keyless! — real name!):
     GET https://www.goodtherapy.org/therapists/{handle}
  5. TherapyTribe (keyless!):
     Not profile-based by username
  6. Open Path Collective (keyless!):
     Not profile-based by username
  7. Zocdoc (keyless! — real name!):
     GET https://www.zocdoc.com/doctor/{handle}
     og:title: "{Full Name} - Zocdoc" ← REAL NAME!
     Shows: specialty, location, insurance, reviews
  8. Healthgrades (already in health_wellness_intel.py) — SKIP
  9. RateMDs (keyless! — real name!):
     GET https://www.ratemds.com/doctor-ratings/{handle}
     og:title: "{Full Name} - RateMDs" ← REAL NAME!
     Shows: specialty, location, reviews
  10. Vitals (already in health_wellness_intel.py) — SKIP
  11. HealthProfs (keyless! — real name!):
       GET https://www.healthprofs.com/cam/practitioner/{handle}
       og:title: "{Full Name} - HealthProfs" ← REAL NAME!

STRATEGY: Psychology Today (real name + specialization!), Zocdoc (real name!), RateMDs
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def mental_health_intel(client: Client, seed: str) -> ModuleResult:
    """Mental health intel: Psychology Today (real name!), Zocdoc (real name!), RateMDs."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="mental_health_intel: no handle")

    findings: list[Finding] = []

    # 1. Psychology Today therapist (real name + specialization!)
    try:
        pt_resp = await client.get(
            "https://www.psychologytoday.com/us/therapists/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pt_resp.status_code == 200:
            html = pt_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            pt_name = re.sub(r'\s*\|\s*Psychology\s*Today.*$', '', og_title, flags=re.IGNORECASE).strip()

            if pt_name and pt_name.lower() != handle.lower() and "psychology" not in pt_name.lower():
                findings.append(Finding(
                    kind="identity", source="mental_health_intel",
                    title="Psychology Today: @" + handle + " → " + pt_name,
                    url="https://www.psychologytoday.com/us/therapists/" + handle,
                    snippet="Psychology Today: handle=" + handle + " name=" + pt_name + " [specialization + location]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "psychology_today",
                          "value": handle, "real_name": pt_name},
                ))
    except Exception:
        pass

    # 2. Zocdoc (real name + specialty + location!)
    try:
        zd_resp = await client.get(
            "https://www.zocdoc.com/doctor/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if zd_resp.status_code == 200:
            html2 = zd_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            zd_name = re.sub(r'\s*[-–]\s*Zocdoc.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if zd_name and zd_name.lower() != handle.lower() and "zocdoc" not in zd_name.lower():
                findings.append(Finding(
                    kind="identity", source="mental_health_intel",
                    title="Zocdoc: @" + handle + " → " + zd_name,
                    url="https://www.zocdoc.com/doctor/" + handle,
                    snippet="Zocdoc: handle=" + handle + " name=" + zd_name + " [specialty + location + insurance]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "zocdoc",
                          "value": handle, "real_name": zd_name},
                ))
    except Exception:
        pass

    # 3. RateMDs (real name + specialty!)
    try:
        rm_resp = await client.get(
            "https://www.ratemds.com/doctor-ratings/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rm_resp.status_code == 200:
            html3 = rm_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            rm_name = re.sub(r'\s*[-–]\s*RateMDs.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if rm_name and rm_name.lower() != handle.lower() and "ratemds" not in rm_name.lower():
                findings.append(Finding(
                    kind="identity", source="mental_health_intel",
                    title="RateMDs: @" + handle + " → " + rm_name,
                    url="https://www.ratemds.com/doctor-ratings/" + handle,
                    snippet="RateMDs: handle=" + handle + " name=" + rm_name + " [doctor ratings + specialty]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "ratemds",
                          "value": handle, "real_name": rm_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="mental_health_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
