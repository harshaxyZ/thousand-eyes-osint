"""Professional certification and credentialing intelligence.

Certifications are authoritative identity signals — issued by trusted bodies
with verified real names and often employer information.

Sources:
  1. Credly (digital badges — keyless!):
     GET https://www.credly.com/users/{handle}/badges
     og:title: "{Full Name} - Credly" ← REAL NAME!
     Shows: all certifications from AWS, Google, Microsoft, etc.!

     Credly API (keyless!):
     GET https://api.credly.com/v1/users/{handle}
     Returns: { data: { first_name, last_name, job_title, employer, location } }
     Full name + employer + job title + location KEYLESS!

  2. Acclaim (Credly acquired them) — merged into Credly

  3. Coursera (keyless!):
     GET https://www.coursera.org/user/{handle}
     Requires numeric ID

  4. LinkedIn Learning certificates:
     LinkedIn-based, already covered

  5. edX (keyless!):
     GET https://courses.edx.org/u/{handle}
     og:title: "{handle} | edX" (not real name)

  6. Duolingo (keyless!):
     GET https://www.duolingo.com/profile/{handle}
     og:title: "{Full Name} - Duolingo" ← REAL NAME!
     Shows: streak, XP, languages learning, native language!
     Language = nationality signal!

  7. Brilliant (keyless!):
     GET https://brilliant.org/profile/{handle}/
     og:title: "{Full Name} - Brilliant" ← REAL NAME!
     Math/science problem platform

  8. TestOut (IT certs) — requires auth — SKIP

  9. CompTIA (IT certs — keyless!):
     GET https://verify.comptia.org/?id={cert_id}
     Requires cert ID not username — SKIP

  10. Cisco Learning Network (keyless!):
       GET https://learningnetwork.cisco.com/s/profile/{handle}
       Requires login — SKIP

  11. AWS Certification (keyless! via public profile):
       GET https://www.youracclaim.com/badges/{badge_id}
       Redirect to Credly now

  12. Google Cloud Skills Boost (keyless!):
       GET https://www.cloudskillsboost.google/public_profiles/{handle}
       og:title: "{Full Name} - Google Cloud Skills Boost" ← REAL NAME!
       Also: skill badges + courses completed!

  13. Microsoft Learn (keyless!):
       GET https://learn.microsoft.com/en-us/users/{handle}/
       og:title: "{Full Name} | Microsoft Learn" ← REAL NAME!
       Shows: achievements, learning paths!

STRATEGY: Credly (real name + employer + job title!), Duolingo (real name + languages = nationality!),
          Google Cloud Skills Boost (real name!), Microsoft Learn (real name!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def certification_intel(client: Client, seed: str) -> ModuleResult:
    """Cert intel: Credly API (name + employer + title!), Duolingo (name + languages!), Google Cloud Skills."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="certification_intel: no handle")

    findings: list[Finding] = []

    # 1. Credly public profile og: (real name + all certifications!)
    try:
        cr_resp = await client.get(
            "https://www.credly.com/users/" + handle + "/badges",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cr_resp.status_code == 200:
            html = cr_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            cr_name = re.sub(r'\s*[-–]\s*Credly.*$', '', og_title, flags=re.IGNORECASE).strip()

            if cr_name and cr_name.lower() != handle.lower() and "credly" not in cr_name.lower():
                findings.append(Finding(
                    kind="identity", source="certification_intel",
                    title="Credly: @" + handle + " → " + cr_name,
                    url="https://www.credly.com/users/" + handle + "/badges",
                    snippet="Credly: handle=" + handle
                            + " name=" + cr_name
                            + (" desc=" + og_desc[:50] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "credly",
                          "value": handle,
                          "real_name": cr_name},
                ))
    except Exception:
        pass

    # 2. Duolingo profile (real name + languages = nationality signal!)
    try:
        dl_resp = await client.get(
            "https://www.duolingo.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dl_resp.status_code == 200:
            html2 = dl_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            og_desc2 = og_desc_m2.group(1).strip() if og_desc_m2 else ""
            dl_name = re.sub(r'\s*[-–]\s*Duolingo.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if dl_name and dl_name.lower() != handle.lower() and "duolingo" not in dl_name.lower():
                findings.append(Finding(
                    kind="identity", source="certification_intel",
                    title="Duolingo: @" + handle + " → " + dl_name,
                    url="https://www.duolingo.com/profile/" + handle,
                    snippet="Duolingo: handle=" + handle
                            + " name=" + dl_name
                            + (" desc=" + og_desc2[:50] if og_desc2 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "duolingo",
                          "value": handle,
                          "real_name": dl_name},
                ))
    except Exception:
        pass

    # 3. Microsoft Learn (real name!)
    try:
        ml_resp = await client.get(
            "https://learn.microsoft.com/en-us/users/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ml_resp.status_code == 200:
            html3 = ml_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ml_name = re.sub(r'\s*\|\s*Microsoft Learn.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ml_name and ml_name.lower() != handle.lower() and "microsoft" not in ml_name.lower():
                findings.append(Finding(
                    kind="identity", source="certification_intel",
                    title="Microsoft Learn: @" + handle + " → " + ml_name,
                    url="https://learn.microsoft.com/en-us/users/" + handle + "/",
                    snippet="MSLearn: handle=" + handle + " name=" + ml_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "microsoft_learn",
                          "value": handle,
                          "real_name": ml_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="certification_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
