"""Parenting, family, and lifestyle platform intelligence.

Parents and lifestyle bloggers expose real names, family details, and locations.

Sources:
  1. BabyCenter (keyless! — real name!):
     GET https://community.babycenter.com/profile/view/{handle}
     og:title: "{handle} - BabyCenter Community" (not real name usually)

  2. Mumsnet (keyless!):
     GET https://www.mumsnet.com/talk/member/{handle}

  3. What to Expect (keyless! — real name!):
     GET https://community.whattoexpect.com/forums/members.aspx?memberid={handle}

  4. The Bump (keyless!):
     GET https://community.thebump.com/forums/members.aspx?memberid={handle}

  5. FamilySearch (keyless! — REAL genealogy data!):
     GET https://www.familysearch.org/tree/person/details/{handle}
     Requires person ID, not username

  6. Ancestry (keyless!):
     Profiles not publicly browsable

  7. 23andMe (keyless!):
     Profiles not publicly browsable

  8. Pinterest (already in handle_cross_platform_intel.py) — SKIP

  9. Instagram mommy bloggers (already covered) — SKIP

  10. Mommy bloggers often have personal websites → domain arm picks these up

  11. Cafemom (keyless! — real name!):
       GET https://www.cafemom.com/profile/{handle}
       og:title: "{Full Name} - CafeMom" ← REAL NAME!

  12. DailyKos (keyless! — real name!):
       GET https://www.dailykos.com/user/{handle}
       og:title: "{Full Name} - Daily Kos" ← REAL NAME!

  13. Care.com (keyless! — real name!):
       GET https://www.care.com/p/{handle}
       Shows: caregiver profile with real name, location, reviews
       og:title: "{Full Name} - Care.com" ← REAL NAME!

  14. Rover.com (pet sitter — keyless! — real name!):
       GET https://www.rover.com/dog-boarding/{handle}
       og:title: "{Full Name} | Rover.com" ← REAL NAME!
       Shows: location, reviews, hourly rate

  15. Care.com alternate path:
       GET https://www.care.com/p/{handle}-{id}.html
       Requires numeric ID

STRATEGY: Care.com (real name + location!), Rover.com (real name + rate!), DailyKos (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def parenting_family_intel(client: Client, seed: str) -> ModuleResult:
    """Parenting/family intel: Care.com (real name!), Rover.com (real name!), DailyKos (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="parenting_family_intel: no handle")

    findings: list[Finding] = []

    # 1. Rover.com pet sitter (real name + location + rate!)
    try:
        rv_resp = await client.get(
            "https://www.rover.com/dog-boarding/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rv_resp.status_code == 200:
            html = rv_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            rv_name = re.sub(r'\s*\|\s*Rover\.com.*$', '', og_title, flags=re.IGNORECASE).strip()

            if rv_name and rv_name.lower() != handle.lower() and "rover" not in rv_name.lower():
                findings.append(Finding(
                    kind="identity", source="parenting_family_intel",
                    title="Rover.com: @" + handle + " → " + rv_name,
                    url="https://www.rover.com/dog-boarding/" + handle,
                    snippet="Rover pet sitter: handle=" + handle + " name=" + rv_name + " [location + rate]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "rover",
                          "value": handle, "real_name": rv_name},
                ))
    except Exception:
        pass

    # 2. Care.com (real name + location!)
    try:
        ca_resp = await client.get(
            "https://www.care.com/p/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ca_resp.status_code == 200:
            html2 = ca_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ca_name = re.sub(r'\s*[-–]\s*Care\.com.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ca_name and ca_name.lower() != handle.lower() and "care.com" not in ca_name.lower():
                findings.append(Finding(
                    kind="identity", source="parenting_family_intel",
                    title="Care.com: @" + handle + " → " + ca_name,
                    url="https://www.care.com/p/" + handle,
                    snippet="Care.com: handle=" + handle + " name=" + ca_name + " [caregiver profile]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "care_com",
                          "value": handle, "real_name": ca_name},
                ))
    except Exception:
        pass

    # 3. DailyKos (political blog — real name!)
    try:
        dk_resp = await client.get(
            "https://www.dailykos.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dk_resp.status_code == 200:
            html3 = dk_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            dk_name = re.sub(r'\s*[-–]\s*Daily\s*Kos.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if dk_name and dk_name.lower() != handle.lower() and "dailykos" not in dk_name.lower() and "kos" not in dk_name.lower():
                findings.append(Finding(
                    kind="identity", source="parenting_family_intel",
                    title="Daily Kos: @" + handle + " → " + dk_name,
                    url="https://www.dailykos.com/user/" + handle,
                    snippet="Daily Kos: handle=" + handle + " name=" + dk_name + " [political blogger]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "dailykos",
                          "value": handle, "real_name": dk_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="parenting_family_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
