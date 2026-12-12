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

    # 4. Strava athlete profile (real name!)
    try:
        st_resp = await client.get(
            "https://www.strava.com/athletes/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if st_resp.status_code == 200:
            html4 = st_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            # Pattern: "{Full Name} | Strava"
            st_name = re.sub(r'\s*\|\s*Strava.*$', '', og_title4, flags=re.IGNORECASE).strip()
            st_name = re.sub(r'\s*[-–]\s*Strava.*$', '', st_name, flags=re.IGNORECASE).strip()

            if st_name and st_name.lower() not in {handle.lower(), "strava", ""} and "strava" not in st_name.lower():
                findings.append(Finding(
                    kind="identity", source="health_wellness_intel",
                    title="Strava: @" + handle + " → " + st_name,
                    url="https://www.strava.com/athletes/" + handle,
                    snippet="Strava: handle=" + handle + " name=" + st_name + " [fitness tracking - real name!]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "strava",
                          "value": handle, "real_name": st_name},
                ))
    except Exception:
        pass

    # 5. MyFitnessPal public profile
    try:
        mfp_resp = await client.get(
            "https://www.myfitnesspal.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mfp_resp.status_code == 200:
            html5 = mfp_resp.text
            # Try og:title for name
            og_title_m5 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html5, re.IGNORECASE)
            og_title5 = og_title_m5.group(1).strip() if og_title_m5 else ""
            # Pattern: "{handle}'s MFP Profile" - not real name in title usually
            # Try og:description for "My name is {FirstName}" pattern
            og_desc_m = re.search(r'<meta[^>]+(?:property="og:description"|name="description")[^>]+content="([^"]+)"', html5, re.IGNORECASE)
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            name_m = re.search(r"My\s+name\s+is\s+([A-Za-z][A-Za-z'-]+(?:\s+[A-Za-z][A-Za-z'-]+)?)", og_desc, re.IGNORECASE)
            mfp_name = name_m.group(1).strip() if name_m else ""

            if not mfp_name:
                mfp_name = re.sub(r"'s\s+(?:MFP|MyFitnessPal).*$", '', og_title5, flags=re.IGNORECASE).strip()
                mfp_name = re.sub(r'\s*[-–]\s*MyFitnessPal.*$', '', mfp_name, flags=re.IGNORECASE).strip()

            if mfp_name and mfp_name.lower() not in {handle.lower(), "myfitnesspal", "mfp", ""} and "fitnesspal" not in mfp_name.lower():
                findings.append(Finding(
                    kind="identity", source="health_wellness_intel",
                    title="MyFitnessPal: @" + handle + " → " + mfp_name,
                    url="https://www.myfitnesspal.com/profile/" + handle,
                    snippet="MyFitnessPal: handle=" + handle + " name=" + mfp_name + " [diet and fitness tracking]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "myfitnesspal",
                          "value": handle, "real_name": mfp_name},
                ))
    except Exception:
        pass

    # 6. AllTrails (hiking/outdoor — real name!)
    try:
        at_resp = await client.get(
            "https://www.alltrails.com/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if at_resp.status_code == 200:
            html6 = at_resp.text
            og_title_m6 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html6, re.IGNORECASE)
            og_title6 = og_title_m6.group(1).strip() if og_title_m6 else ""
            at_name = re.sub(r'\s*[-–|]\s*AllTrails.*$', '', og_title6, flags=re.IGNORECASE).strip()
            at_name = re.sub(r"'s\s+Profile.*$", '', at_name, flags=re.IGNORECASE).strip()

            if at_name and at_name.lower() not in {handle.lower(), "alltrails", ""} and "alltrails" not in at_name.lower():
                findings.append(Finding(
                    kind="identity", source="health_wellness_intel",
                    title="AllTrails: @" + handle + " → " + at_name,
                    url="https://www.alltrails.com/members/" + handle,
                    snippet="AllTrails: handle=" + handle + " name=" + at_name + " [hiking and outdoor activities]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "alltrails",
                          "value": handle, "real_name": at_name},
                ))
    except Exception:
        pass

    # 7. Garmin Connect profile
    try:
        gc_resp = await client.get(
            "https://connect.garmin.com/modern/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gc_resp.status_code == 200:
            html7 = gc_resp.text
            og_title_m7 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html7, re.IGNORECASE)
            og_title7 = og_title_m7.group(1).strip() if og_title_m7 else ""
            gc_name = re.sub(r'\s*[-–|]\s*Garmin.*$', '', og_title7, flags=re.IGNORECASE).strip()

            if gc_name and gc_name.lower() not in {handle.lower(), "garmin", "garmin connect", ""} and "garmin" not in gc_name.lower():
                findings.append(Finding(
                    kind="identity", source="health_wellness_intel",
                    title="Garmin Connect: @" + handle + " → " + gc_name,
                    url="https://connect.garmin.com/modern/profile/" + handle,
                    snippet="Garmin Connect: handle=" + handle + " name=" + gc_name + " [GPS fitness tracking]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "garmin_connect",
                          "value": handle, "real_name": gc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="health_wellness_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
