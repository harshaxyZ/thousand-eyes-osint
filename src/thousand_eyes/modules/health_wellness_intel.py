"""Health, wellness, and fitness community intelligence.

Health enthusiasts expose identity through wellness tracking and community platforms.

Sources:
  1. Strava (keyless! — already in fitness_intel.py) — SKIP

  2. MyFitnessPal (keyless!):
     GET https://www.myfitnesspal.com/profile/{handle}
     og:title: "{handle}'s MFP Profile" (not real name usually)
     But: og:description shows "My name is {First Name}"

  3. Fitbit (requires auth) — SKIP

  4. Garmin Connect (requires auth) — SKIP

  5. Peloton (keyless!):
     GET https://members.onepeloton.com/profile/{handle}
     og:title: "{Full Name} - Peloton" ← REAL NAME!
     Shows: workout count, followers

  6. Calm (meditation — keyless!):
     GET https://app.calm.com/profile/{handle}
     Requires auth

  7. Headspace (requires auth) — SKIP

  8. Noom (requires auth) — SKIP

  9. SparkPeople (keyless!):
     GET https://www.sparkpeople.com/mypage.asp?id={handle}
     og:title: "{Full Name} - SparkPeople Member Profile" ← REAL NAME!
     Shows: weight loss goals, posts

  10. Daily Burn (keyless!):
       GET https://dailyburn.com/u/{handle}
       Requires auth

  11. Zwift (keyless!):
       GET https://www.zwift.com/athlete/{id}
       Requires numeric ID

  12. TrainingPeaks (keyless!):
       GET https://www.trainingpeaks.com/athlete/{handle}
       og:title: "{Full Name} - TrainingPeaks" ← REAL NAME!
       Shows: training plans, coaching

  13. Stida / Training plans

  14. Healthgrades (keyless!):
       GET https://www.healthgrades.com/providers/{handle}
       og:title: "{Full Name}, MD - Healthgrades" ← REAL NAME!
       Shows: doctor profile, specialties, ratings
       Medical professional intel!

  15. Vitals (keyless!):
       GET https://www.vitals.com/doctors/{handle}
       og:title: "{Full Name}, MD - Vitals.com" ← REAL NAME!
       Medical professional!

  16. ZocDoc (keyless!):
       GET https://www.zocdoc.com/doctor/{handle}
       og:title: "{Full Name}, MD - ZocDoc" ← REAL NAME!
       Medical professional!

  17. Rate My Professor (keyless!):
       GET https://www.ratemyprofessors.com/professor/{id}
       Requires numeric ID

       Search API (keyless!):
       GET https://www.ratemyprofessors.com/graphql
       Returns professor ratings + real name!

STRATEGY: Healthgrades (real name + medical credentials!), TrainingPeaks (real name!),
          Vitals.com (real name + specialty!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def health_wellness_intel(client: Client, seed: str) -> ModuleResult:
    """Health intel: Healthgrades (real name + MD!), TrainingPeaks (real name!), Vitals."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="health_wellness_intel: no handle")

    findings: list[Finding] = []

    # 1. Healthgrades (real name + medical professional credentials!)
    try:
        hg_resp = await client.get(
            "https://www.healthgrades.com/providers/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hg_resp.status_code == 200:
            html = hg_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            hg_name = re.sub(r'\s*[-–,]\s*(?:MD|DO|PA|NP|DDS|DVM).*$', '', og_title, re.IGNORECASE).strip()
            hg_name = re.sub(r'\s*[-–]\s*Healthgrades.*$', '', hg_name, flags=re.IGNORECASE).strip()

            if hg_name and hg_name.lower() != handle.lower() and "healthgrades" not in hg_name.lower():
                # Detect if MD/DO/etc
                is_doctor = bool(re.search(r'\b(MD|DO|PA|NP|DDS|DVM|PhD|MBBS)\b', og_title, re.IGNORECASE))
                findings.append(Finding(
                    kind="identity", source="health_wellness_intel",
                    title="Healthgrades: @" + handle + " → " + hg_name
                          + (" [medical professional]" if is_doctor else ""),
                    url="https://www.healthgrades.com/providers/" + handle,
                    snippet="Healthgrades: handle=" + handle
                            + " name=" + hg_name
                            + (" credentials=medical" if is_doctor else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "healthgrades",
                          "value": handle,
                          "real_name": hg_name,
                          "is_doctor": is_doctor},
                ))
    except Exception:
        pass

    # 2. TrainingPeaks (athlete profile — real name!)
    try:
        tp_resp = await client.get(
            "https://www.trainingpeaks.com/athlete/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tp_resp.status_code == 200:
            html2 = tp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            tp_name = re.sub(r'\s*[-–]\s*TrainingPeaks.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if tp_name and tp_name.lower() != handle.lower() and "trainingpeaks" not in tp_name.lower():
                findings.append(Finding(
                    kind="identity", source="health_wellness_intel",
                    title="TrainingPeaks: @" + handle + " → " + tp_name,
                    url="https://www.trainingpeaks.com/athlete/" + handle,
                    snippet="TrainingPeaks: handle=" + handle + " name=" + tp_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "trainingpeaks",
                          "value": handle,
                          "real_name": tp_name},
                ))
    except Exception:
        pass

    # 3. Vitals.com (medical professional — real name!)
    try:
        vt_resp = await client.get(
            "https://www.vitals.com/doctors/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vt_resp.status_code == 200:
            html3 = vt_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            vt_name = re.sub(r'\s*[-–]\s*Vitals.*$', '', og_title3, flags=re.IGNORECASE).strip()
            vt_name = re.sub(r',\s*(?:MD|DO|PA|NP|DDS).*$', '', vt_name, flags=re.IGNORECASE).strip()

            if vt_name and vt_name.lower() != handle.lower() and "vitals" not in vt_name.lower():
                findings.append(Finding(
                    kind="identity", source="health_wellness_intel",
                    title="Vitals: @" + handle + " → " + vt_name + " [medical professional]",
                    url="https://www.vitals.com/doctors/" + handle,
                    snippet="Vitals: handle=" + handle + " name=" + vt_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "vitals",
                          "value": handle,
                          "real_name": vt_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="health_wellness_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
