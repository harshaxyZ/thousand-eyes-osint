"""Education and learning platform intelligence — Coursera, Udemy, Khan Academy.

Learners and instructors on education platforms reveal professional info.

Sources:
  1. Coursera (keyless!):
     GET https://www.coursera.org/user/v1/users/{userId}
     Requires knowing user ID

     But instructor pages:
     GET https://www.coursera.org/instructor/{handle}
     og:title: "{Full Name} - Coursera Instructor" ← REAL NAME!

  2. Udemy (keyless!):
     GET https://www.udemy.com/user/{handle}/
     og:title: "{Full Name} - Udemy" ← REAL NAME!
     og:description: bio + number of students + courses

  3. Teachable (keyless!):
     Requires knowing the school subdomain

  4. edX (keyless!):
     Instructor profiles are public

  5. Skillshare (keyless!):
     GET https://www.skillshare.com/en/user/{handle}
     og:title: "{Full Name}" ← REAL NAME!

  6. Khan Academy (keyless!):
     GET https://www.khanacademy.org/profile/{handle}/
     og:title: "{Full Name} | Khan Academy" ← REAL NAME!
     Interesting: shows badges, coins earned (engagement level!)

  7. Duolingo (keyless! — already in handle_variation_intel.py):
     Already covered via Duolingo API (name + streak!)

  8. Codecademy (keyless!):
     GET https://www.codecademy.com/profiles/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     Shows badges, courses completed

  9. FreeCodeCamp (keyless!):
     GET https://www.freecodecamp.org/certification/{handle}
     Not easily findable by handle (certification URLs)

     But: freeCodeCamp developer portfolio:
     GET https://www.freecodecamp.org/news/author/{handle}/
     og:title: "{Full Name}" ← REAL NAME!

  10. Coursera achievements (badge sharing is public):
       Credly/Acclaim (badge metadata has person's name!)

STRATEGY: Udemy (name + students count!), Khan Academy (name!), Codecademy (name!), freeCodeCamp
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def education_intel(client: Client, seed: str) -> ModuleResult:
    """Education intel: Udemy (name + students!), Khan Academy (name!), Codecademy (name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="education_intel: no handle")

    findings: list[Finding] = []

    # 1. Udemy instructor profile (keyless! — real name + students count!)
    try:
        udemy_resp = await client.get(
            "https://www.udemy.com/user/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if udemy_resp.status_code == 200:
            html = udemy_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            udemy_name = re.sub(r'\s*[-–]\s*Udemy.*$', '', og_title).strip()

            # Student count
            students_m = re.search(r'(\d[\d,]+)\s*student', html, re.IGNORECASE)
            students = students_m.group(1) if students_m else ""

            if udemy_name and udemy_name.lower() != handle.lower() and "udemy" not in udemy_name.lower():
                findings.append(Finding(
                    kind="identity", source="education_intel",
                    title="Udemy: @" + handle + " → " + udemy_name
                          + (" (" + students + " students)" if students else ""),
                    url="https://www.udemy.com/user/" + handle + "/",
                    snippet="Udemy: handle=" + handle
                            + " name=" + udemy_name
                            + (" students=" + students if students else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "udemy",
                          "value": handle,
                          "real_name": udemy_name},
                ))
    except Exception:
        pass

    # 2. Khan Academy profile (keyless! — real name!)
    try:
        ka_resp = await client.get(
            "https://www.khanacademy.org/profile/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ka_resp.status_code == 200:
            html2 = ka_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ka_name = re.sub(r'\s*\|\s*Khan Academy.*$', '', og_title2).strip()

            if ka_name and ka_name.lower() != handle.lower() and "khan" not in ka_name.lower():
                findings.append(Finding(
                    kind="identity", source="education_intel",
                    title="Khan Academy: @" + handle + " → " + ka_name,
                    url="https://www.khanacademy.org/profile/" + handle + "/",
                    snippet="KhanAcademy: handle=" + handle + " name=" + ka_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "khanacademy",
                          "value": handle,
                          "real_name": ka_name},
                ))
    except Exception:
        pass

    # 3. Codecademy profile (keyless! — real name!)
    try:
        cc_resp = await client.get(
            "https://www.codecademy.com/profiles/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cc_resp.status_code == 200:
            html3 = cc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            cc_name = re.sub(r'\s*[-–|]\s*(Codecademy)?.*$', '', og_title3).strip()

            if cc_name and cc_name.lower() != handle.lower() and "codecademy" not in cc_name.lower():
                findings.append(Finding(
                    kind="identity", source="education_intel",
                    title="Codecademy: @" + handle + " → " + cc_name,
                    url="https://www.codecademy.com/profiles/" + handle,
                    snippet="Codecademy: handle=" + handle + " name=" + cc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "codecademy",
                          "value": handle,
                          "real_name": cc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="education_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
