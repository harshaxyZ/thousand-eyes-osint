"""Dating and social discovery platform intelligence.

Dating profiles expose real photos, real names (first name), age, location.

Sources:
  1. OkCupid (keyless! — real name or alias!):
     GET https://www.okcupid.com/profile/{handle}
     og:title: "{handle} - OkCupid" (not always real name but confirms account)

  2. Bumble (keyless!):
     Bumble profiles are not publicly browsable by username

  3. Tinder (keyless!):
     Tinder profiles are not publicly browsable

  4. Hinge (not public) — SKIP

  5. Plenty of Fish (PoF — keyless!):
     GET https://www.pof.com/viewprofile.aspx?profile_id={id}
     Requires numeric profile ID

  6. Zoosk (keyless!):
     GET https://www.zoosk.com/en/dating/member/{handle}

  7. Badoo (keyless!):
     GET https://badoo.com/profile/{handle}

  8. MeetMe (keyless!):
     GET https://www.meetme.com/{handle}
     og:title: "{Full Name} - MeetMe" ← REAL NAME!

  9. Meetic (European dating — keyless!):
     GET https://www.meetic.com/app/profile/{handle}

  10. SkipTheDishes (keyless) — not dating — SKIP

  11. Meetup (interest groups — keyless!):
       GET https://www.meetup.com/members/{handle}
       og:title: "{Full Name} - Meetup" ← REAL NAME!
       Also shows location!

  12. VSCO (keyless! — real name!):
       GET https://vsco.co/{handle}
       og:title: "{Full Name} | VSCO" ← REAL NAME!
       Photography community (not dating but social)

STRATEGY: Meetup (real name + location!), VSCO (real name + photos!), MeetMe (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def dating_social_intel(client: Client, seed: str) -> ModuleResult:
    """Dating/social intel: Meetup (real name + location!), VSCO (real name!), MeetMe (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="dating_social_intel: no handle")

    findings: list[Finding] = []

    # 1. Meetup (real name + location!)
    try:
        mu_resp = await client.get(
            "https://www.meetup.com/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mu_resp.status_code == 200:
            html = mu_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            mu_name = re.sub(r'\s*[-–]\s*Meetup.*$', '', og_title, flags=re.IGNORECASE).strip()

            # Location from og:description
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            loc_m = re.search(r'(?:from|in|lives\s+in)\s+([A-Z][^,\.]+(?:,\s*[A-Z][^,\.]+)?)', og_desc)
            location = loc_m.group(1).strip() if loc_m else ""

            if mu_name and mu_name.lower() != handle.lower() and "meetup" not in mu_name.lower():
                findings.append(Finding(
                    kind="identity", source="dating_social_intel",
                    title="Meetup: @" + handle + " → " + mu_name + ((" [" + location + "]") if location else ""),
                    url="https://www.meetup.com/members/" + handle,
                    snippet="Meetup: handle=" + handle + " name=" + mu_name + (" location=" + location if location else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "meetup",
                          "value": handle, "real_name": mu_name,
                          **({"location": location} if location else {})},
                ))
    except Exception:
        pass

    # 2. VSCO (real name + photography!)
    try:
        vs_resp = await client.get(
            "https://vsco.co/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vs_resp.status_code == 200:
            html2 = vs_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            vs_name = re.sub(r'\s*\|\s*VSCO.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if vs_name and vs_name.lower() != handle.lower() and "vsco" not in vs_name.lower():
                findings.append(Finding(
                    kind="identity", source="dating_social_intel",
                    title="VSCO: @" + handle + " → " + vs_name,
                    url="https://vsco.co/" + handle,
                    snippet="VSCO: handle=" + handle + " name=" + vs_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "vsco",
                          "value": handle, "real_name": vs_name},
                ))
    except Exception:
        pass

    # 3. MeetMe (real name!)
    try:
        mm_resp = await client.get(
            "https://www.meetme.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mm_resp.status_code == 200:
            html3 = mm_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            mm_name = re.sub(r'\s*[-–]\s*MeetMe.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if mm_name and mm_name.lower() != handle.lower() and "meetme" not in mm_name.lower():
                findings.append(Finding(
                    kind="identity", source="dating_social_intel",
                    title="MeetMe: @" + handle + " → " + mm_name,
                    url="https://www.meetme.com/" + handle,
                    snippet="MeetMe: handle=" + handle + " name=" + mm_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "meetme",
                          "value": handle, "real_name": mm_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dating_social_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
