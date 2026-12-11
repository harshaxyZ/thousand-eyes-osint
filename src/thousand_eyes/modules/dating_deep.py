"""Dating platform deep intelligence — Tinder, Bumble, Hinge, OKCupid, Match.

Dating profile data can reveal a lot (name, photos, location, interests, job):

IMPORTANT: These platforms are intentionally designed to limit data harvesting.
Most require authentication or location-based access.

What IS publicly accessible (keyless):

  1. Tinder: No public search API. Some data via reverse-engineered endpoints
     but these change constantly. Skip in favor of:
     - Dating profile photos can be reverse-searched (image_intel arm)

  2. Bumble: No public API
     Skip

  3. OKCupid (keyless!):
     GET https://www.okcupid.com/profile/{handle}
     Returns: public profile if set to visible
     og:title: "{Name}, Age, Location"
     Contains: interests, questions answered, essays

  4. Hinge: No public API, skip

  5. POF (Plenty of Fish):
     GET https://www.pof.com/profile/{handle}
     Keyless HTML if public profile

  6. Badoo:
     No public API, skip

  7. FetLife (kink social network):
     GET https://fetlife.com/{handle}
     Keyless if public profile
     og:title: "{Name}, {Age}/{gender}/{orientation}"
     Reveals: age, location, orientation, interests

  8. SpeedDate:
     Skip

  9. eHarmony:
     Paid, requires auth — skip

  10. Adult FriendFinder (AFF):
      Not appropriate for passive OSINT

  11. ALTERNATIVE: Check if handle appears in dating-related GitHub repos,
      or if dating profile links appear in Wayback Machine!

  12. Dating profile aggregators:
      Some OSINT tools specifically search dating sites:
      - truthfinder.com (commercial)
      - spokeo.com (commercial)
      These are paid; we don't use them

STRATEGY: Focus on OKCupid (most open) and infer from other profiles.
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def dating_deep(client: Client, seed: str) -> ModuleResult:
    """Dating platform intel: OKCupid public profile, FetLife (passive only)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="dating_deep: no handle")

    findings: list[Finding] = []

    # 1. OKCupid public profile
    try:
        okcupid_resp = await client.get(
            "https://www.okcupid.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if okcupid_resp.status_code == 200:
            html = okcupid_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,100})"', html)
            og_desc_m = re.search(r'<meta property="og:description" content="([^"]{3,200})"', html)

            if og_title_m and "okcupid" not in og_title_m.group(1).lower()[:8]:
                title = og_title_m.group(1).strip()
                desc = og_desc_m.group(1).strip() if og_desc_m else ""

                # OKCupid title format: "Name, Age, City"
                # Extract: name, age, location
                parts = [p.strip() for p in title.split(",")]
                ok_name = parts[0] if parts else ""
                ok_age = parts[1] if len(parts) > 1 else ""
                ok_city = parts[2] if len(parts) > 2 else ""

                if ok_name and ok_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="account", source="dating_deep",
                        title="OKCupid: " + ok_name
                              + (" " + ok_age if ok_age else "")
                              + (" | " + ok_city if ok_city else ""),
                        url="https://www.okcupid.com/profile/" + handle,
                        snippet="OKCupid: name=" + ok_name + " age=" + ok_age
                                + " city=" + ok_city + " desc=" + desc[:60],
                        evidence="profile_page", tier=1,
                        data={"class": "account", "platform": "okcupid"},
                    ))

                    if ok_name and len(ok_name) > 2:
                        findings.append(Finding(
                            kind="identity", source="dating_deep",
                            title="OKCupid real name: " + ok_name,
                            url="https://www.okcupid.com/profile/" + handle,
                            snippet="OKCupid profile name=" + ok_name,
                            evidence="profile_page", tier=1,
                            data={"class": "name", "value": ok_name},
                        ))

                    if ok_city:
                        findings.append(Finding(
                            kind="signal", source="dating_deep",
                            title="OKCupid location: " + ok_city,
                            url="https://www.okcupid.com/profile/" + handle,
                            snippet="OKCupid city=" + ok_city,
                            evidence="profile_page", tier=1,
                            data={"class": "location", "value": ok_city},
                        ))
    except Exception:
        pass

    # 2. POF (Plenty of Fish)
    try:
        pof_resp = await client.get(
            "https://www.pof.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pof_resp.status_code == 200:
            html = pof_resp.text
            og_title_m = re.search(r'<meta property="og:title" content="([^"]{3,80})"', html)
            if og_title_m and "pof" not in og_title_m.group(1).lower()[:4]:
                pof_title = og_title_m.group(1).strip()
                findings.append(Finding(
                    kind="account", source="dating_deep",
                    title="POF: " + pof_title[:60],
                    url="https://www.pof.com/profile/" + handle,
                    snippet="Plenty of Fish: " + pof_title,
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "pof"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dating_deep: no dating profiles for: " + handle)
    return ModuleResult(findings=findings)
