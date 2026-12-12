"""Professional network and B2B platform intelligence.

Professional platforms expose real identity through career profiles.

Sources:
  1. AngelList / Wellfound (keyless! — already in wellfound_profile) — SKIP

  2. Crunchbase (keyless! — already in startup_intel.py) — SKIP

  3. ProductHunt (keyless! — already in product_hunt arm) — SKIP

  4. Contra (freelancer platform — keyless!):
     GET https://contra.com/{handle}
     og:title: "{Full Name} - Contra" ← REAL NAME!
     Shows: skills, hourly rate, projects

  5. Toptal (keyless!):
     GET https://www.toptal.com/#hire-just-{handle}-today
     Requires specific URL format

  6. Fiverr (keyless!):
     GET https://www.fiverr.com/{handle}
     og:title: "{handle} - Fiverr" (not real name usually)
     But: og:description shows "My name is {First Name}"

  7. Upwork (keyless!):
     GET https://www.upwork.com/freelancers/{handle}
     Requires auth

  8. Freelancer.com (keyless!):
     GET https://www.freelancer.com/u/{handle}
     og:title: "{Full Name} - Freelancer.com" ← REAL NAME!
     Shows: skills, rating, country

  9. PeoplePerHour (keyless!):
     GET https://www.peopleperhour.com/freelancer/{handle}
     og:title: "{Full Name} - PeoplePerHour" ← REAL NAME!
     Shows: skills, rating, location

  10. Guru.com (keyless!):
       GET https://www.guru.com/freelancers/{handle}
       og:title: "{Full Name} - Freelancer Profile | Guru" ← REAL NAME!
       Shows: skills, hourly rate

  11. Bark.com (keyless!):
       GET https://www.bark.com/{handle}
       Service provider platform

  12. Thumbtack (keyless!):
       GET https://www.thumbtack.com/profile/{handle}
       Service provider platform

  13. Clarity.fm (keyless!):
       GET https://clarity.fm/{handle}
       og:title: "{Full Name} - Clarity.fm" ← REAL NAME!
       Expert calls platform

  14. Superpeer (keyless!):
       GET https://superpeer.com/{handle}
       og:title: "{Full Name} - Superpeer" ← REAL NAME!
       1-on-1 video calls

  15. MentorCruise (keyless!):
       GET https://mentorcruise.com/mentor/{handle}
       og:title: "{Full Name} - MentorCruise" ← REAL NAME!
       Shows: skills, background, reviews

STRATEGY: Freelancer.com (real name + country!), Clarity.fm (real name!),
          MentorCruise (real name!), Contra (real name + skills!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def professional_network_intel(client: Client, seed: str) -> ModuleResult:
    """Professional network intel: Freelancer.com (real name!), Clarity.fm, MentorCruise."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="professional_network_intel: no handle")

    findings: list[Finding] = []

    # 1. Freelancer.com (real name + country!)
    try:
        fl_resp = await client.get(
            "https://www.freelancer.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fl_resp.status_code == 200:
            html = fl_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            fl_name = re.sub(r'\s*[-–]\s*Freelancer\.com.*$', '', og_title, flags=re.IGNORECASE).strip()

            if fl_name and fl_name.lower() != handle.lower() and "freelancer" not in fl_name.lower():
                findings.append(Finding(
                    kind="identity", source="professional_network_intel",
                    title="Freelancer.com: @" + handle + " → " + fl_name,
                    url="https://www.freelancer.com/u/" + handle,
                    snippet="Freelancer.com: handle=" + handle + " name=" + fl_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "freelancer",
                          "value": handle,
                          "real_name": fl_name},
                ))
    except Exception:
        pass

    # 2. Clarity.fm (real name!)
    try:
        cl_resp = await client.get(
            "https://clarity.fm/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cl_resp.status_code == 200:
            html2 = cl_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            cl_name = re.sub(r'\s*[-–]\s*Clarity\.fm.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if cl_name and cl_name.lower() != handle.lower() and "clarity" not in cl_name.lower():
                findings.append(Finding(
                    kind="identity", source="professional_network_intel",
                    title="Clarity.fm: @" + handle + " → " + cl_name,
                    url="https://clarity.fm/" + handle,
                    snippet="Clarity.fm: handle=" + handle + " name=" + cl_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "clarity.fm",
                          "value": handle,
                          "real_name": cl_name},
                ))
    except Exception:
        pass

    # 3. MentorCruise (real name + skills!)
    try:
        mc_resp = await client.get(
            "https://mentorcruise.com/mentor/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mc_resp.status_code == 200:
            html3 = mc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            mc_name = re.sub(r'\s*[-–]\s*MentorCruise.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if mc_name and mc_name.lower() != handle.lower() and "mentorcruise" not in mc_name.lower():
                findings.append(Finding(
                    kind="identity", source="professional_network_intel",
                    title="MentorCruise: @" + handle + " → " + mc_name,
                    url="https://mentorcruise.com/mentor/" + handle,
                    snippet="MentorCruise: handle=" + handle + " name=" + mc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "mentorcruise",
                          "value": handle,
                          "real_name": mc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="professional_network_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
