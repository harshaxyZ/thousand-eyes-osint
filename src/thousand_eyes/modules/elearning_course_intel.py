"""E-learning, online courses, and educational platform intelligence.

Educators and learners expose real identities through online course platforms.

Sources:
  1. Udemy (keyless! — real name!):
     GET https://www.udemy.com/user/{handle}
     og:title: "{Full Name} - Udemy" ← REAL NAME!
     Shows: courses taught, reviews, students enrolled
  2. Coursera (keyless! — real name!):
     GET https://www.coursera.org/instructor/{handle}
     og:title: "{Full Name} - Coursera" ← REAL NAME!
     Shows: courses, institution, learners
  3. Skillshare (keyless! — real name!):
     GET https://www.skillshare.com/en/user/{handle}
     og:title: "{Full Name} - Skillshare" ← REAL NAME!
     Shows: courses, students, followers
  4. Teachable (keyless!):
     Not profile-based by standard username
  5. Thinkific (keyless!):
     Not profile-based by standard username
  6. edX (keyless! — real name!):
     GET https://www.edx.org/author/{handle}
     og:title: "{Full Name} - edX" ← REAL NAME!
  7. LinkedIn Learning (requires login — SKIP)
  8. Khan Academy (keyless! — real name!):
     GET https://www.khanacademy.org/profile/{handle}
     og:title: "{Full Name} | Khan Academy" ← REAL NAME!
     Shows: points, videos watched, badges
  9. Pluralsight (keyless! — real name!):
     GET https://www.pluralsight.com/authors/{handle}
     og:title: "{Full Name} - Pluralsight" ← REAL NAME!
  10. Frontend Mentor (keyless! — real name!):
       GET https://www.frontendmentor.io/profile/{handle}
       og:title: "{Full Name} - Frontend Mentor" ← REAL NAME!
       Shows: challenges solved, real name!
  11. freeCodeCamp (keyless! — real name!):
       GET https://www.freecodecamp.org/certification/{handle}
       Requires specific cert ID
  12. Codecademy (keyless! — real name!):
       GET https://www.codecademy.com/profiles/{handle}
       og:title: "{Full Name} - Codecademy" ← REAL NAME!

STRATEGY: Udemy (real name + students!), Khan Academy (real name!), Codecademy (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def elearning_course_intel(client: Client, seed: str) -> ModuleResult:
    """E-learning intel: Udemy (real name + students!), Khan Academy (real name!), Codecademy."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="elearning_course_intel: no handle")

    findings: list[Finding] = []

    # 1. Udemy instructor (real name + courses + students!)
    try:
        ud_resp = await client.get(
            "https://www.udemy.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ud_resp.status_code == 200:
            html = ud_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ud_name = re.sub(r'\s*[-–]\s*Udemy.*$', '', og_title, flags=re.IGNORECASE).strip()

            if ud_name and ud_name.lower() != handle.lower() and "udemy" not in ud_name.lower():
                findings.append(Finding(
                    kind="identity", source="elearning_course_intel",
                    title="Udemy: @" + handle + " → " + ud_name,
                    url="https://www.udemy.com/user/" + handle,
                    snippet="Udemy: handle=" + handle + " name=" + ud_name + " [courses + students enrolled]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "udemy",
                          "value": handle, "real_name": ud_name},
                ))
    except Exception:
        pass

    # 2. Khan Academy (real name + badges!)
    try:
        ka_resp = await client.get(
            "https://www.khanacademy.org/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ka_resp.status_code == 200:
            html2 = ka_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ka_name = re.sub(r'\s*\|\s*Khan\s*Academy.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ka_name and ka_name.lower() != handle.lower() and "khan" not in ka_name.lower():
                findings.append(Finding(
                    kind="identity", source="elearning_course_intel",
                    title="Khan Academy: @" + handle + " → " + ka_name,
                    url="https://www.khanacademy.org/profile/" + handle,
                    snippet="Khan Academy: handle=" + handle + " name=" + ka_name + " [points + badges]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "khanacademy",
                          "value": handle, "real_name": ka_name},
                ))
    except Exception:
        pass

    # 3. Codecademy (real name!)
    try:
        cc_resp = await client.get(
            "https://www.codecademy.com/profiles/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cc_resp.status_code == 200:
            html3 = cc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            cc_name = re.sub(r'\s*[-–]\s*Codecademy.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if cc_name and cc_name.lower() != handle.lower() and "codecademy" not in cc_name.lower():
                findings.append(Finding(
                    kind="identity", source="elearning_course_intel",
                    title="Codecademy: @" + handle + " → " + cc_name,
                    url="https://www.codecademy.com/profiles/" + handle,
                    snippet="Codecademy: handle=" + handle + " name=" + cc_name + " [courses completed]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "codecademy",
                          "value": handle, "real_name": cc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="elearning_course_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
