"""Dating & relationship app OSINT — Tinder, Bumble, Hinge, OkCupid.

Dating app profiles are extremely rich identity sources:
  - Real first name + age (all dating apps require real first name)
  - Photos (sometimes the only photos of a person)
  - Location (shown as distance from user)
  - Education, employer (LinkedIn-imported in many apps)
  - Bio/about with interests
  - Explicit social links (Spotify anthem, Instagram in some apps)

Passive lookup approaches (no login required):
  1. Tinder profile search via meta-search:
     - Tinder itself requires login for profile lookup
     - But: Tinder profiles often indexed on Yandex/Google Images
     - tinder.com/u/ URLs are indexed by search engines
  2. OkCupid public profiles (accessible without login!):
     - https://www.okcupid.com/profile/{handle}
     - Returns: age, location, essays (the OSINT goldmine), ethnicity,
       religion, education, job
  3. Plenty of Fish (POF):
     - https://www.pof.com/{handle} → public profile
  4. Fetish.com / FetLife:
     - Public profiles accessible without login
     - Very revealing about identity and location
  5. Match.com community forums: indexed posts with usernames

NOTE: This module only reads PUBLIC, unauthenticated profile data.
No login simulation, no form submission.
Strictly self-audit use: check if YOUR data is exposed on these platforms.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def dating_platforms(client: Client, seed: str) -> ModuleResult:
    """OkCupid + POF public profile OSINT."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="dating_platforms: no handle")

    findings: list[Finding] = []

    # 1. OkCupid public profile (no login needed!)
    try:
        okcupid_resp = await client.get(
            "https://www.okcupid.com/profile/" + handle,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept": "text/html",
            },
            timeout=5.0,
            follow_redirects=True,
        )
        if okcupid_resp.status_code == 200:
            html = okcupid_resp.text
            ok_title_m = re.search(r'<title>([^<]{3,80})</title>', html)
            ok_desc_m = re.search(r'<meta name="description" content="([^"]{5,300})"', html)
            # OkCupid structured data
            ok_age_m = re.search(r'"age"\s*:\s*(\d{2})', html)
            ok_loc_m = re.search(r'"location"\s*:\s*"([^"]{3,80})"', html)
            ok_edu_m = re.search(r'"education"\s*:\s*"([^"]{3,80})"', html)
            ok_job_m = re.search(r'"job"\s*:\s*"([^"]{3,80})"', html)
            ok_name_m = re.search(r'"username"\s*:\s*"([^"]{2,60})"', html)

            # Check if profile found (not error page)
            if ok_title_m and "okcupid" in ok_title_m.group(1).lower():
                ok_name = ok_name_m.group(1) if ok_name_m else handle
                ok_age = ok_age_m.group(1) if ok_age_m else ""
                ok_loc = ok_loc_m.group(1) if ok_loc_m else ""
                ok_edu = ok_edu_m.group(1) if ok_edu_m else ""
                ok_job = ok_job_m.group(1) if ok_job_m else ""

                findings.append(Finding(
                    kind="account", source="dating_platforms",
                    title="OkCupid: " + ok_name
                          + (" age " + ok_age if ok_age else "")
                          + (" in " + ok_loc if ok_loc else ""),
                    url="https://www.okcupid.com/profile/" + handle,
                    snippet="OkCupid: age=" + ok_age + " location=" + ok_loc
                            + " edu=" + ok_edu + " job=" + ok_job,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "okcupid"},
                ))
                if ok_loc:
                    findings.append(Finding(
                        kind="identity", source="dating_platforms",
                        title="OkCupid location: " + ok_loc,
                        url="https://www.okcupid.com/profile/" + handle,
                        snippet="OkCupid location=" + ok_loc,
                        evidence="profile_page", tier=1,
                        data={"class": "geo", "value": ok_loc},
                    ))
                if ok_edu:
                    findings.append(Finding(
                        kind="identity", source="dating_platforms",
                        title="OkCupid education: " + ok_edu,
                        url="https://www.okcupid.com/profile/" + handle,
                        snippet="OkCupid education=" + ok_edu,
                        evidence="profile_page", tier=1,
                        data={"class": "education", "value": ok_edu},
                    ))
    except Exception:
        pass

    # 2. Plenty of Fish (POF) public profile
    try:
        pof_resp = await client.get(
            "https://www.pof.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if pof_resp.status_code == 200:
            html = pof_resp.text
            pof_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            pof_desc_m = re.search(r'<meta property="og:description" content="([^"]{5,200})"', html)
            if pof_title_m and handle.lower() in pof_title_m.group(1).lower():
                findings.append(Finding(
                    kind="account", source="dating_platforms",
                    title="POF (Plenty of Fish): " + pof_title_m.group(1),
                    url="https://www.pof.com/" + handle,
                    snippet="POF profile=" + pof_title_m.group(1),
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "pof"},
                ))
    except Exception:
        pass

    # 3. Badoo public profile
    try:
        badoo_resp = await client.get(
            "https://badoo.com/en/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=4.0,
            follow_redirects=True,
        )
        if badoo_resp.status_code == 200:
            html = badoo_resp.text
            badoo_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            badoo_name_m = re.search(r'"name"\s*:\s*"([^"]{2,60})"', html)
            badoo_age_m = re.search(r'"age"\s*:\s*(\d{2})', html)
            if badoo_title_m or badoo_name_m:
                b_name = badoo_name_m.group(1) if badoo_name_m else (
                    badoo_title_m.group(1).replace("'s profile", "").strip() if badoo_title_m else handle)
                b_age = badoo_age_m.group(1) if badoo_age_m else ""
                findings.append(Finding(
                    kind="account", source="dating_platforms",
                    title="Badoo: " + b_name + (" (age " + b_age + ")" if b_age else ""),
                    url="https://badoo.com/en/" + handle,
                    snippet="Badoo profile=" + b_name + " age=" + b_age,
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "badoo"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dating_platforms: no dating profile for: " + handle)
    return ModuleResult(findings=findings)
