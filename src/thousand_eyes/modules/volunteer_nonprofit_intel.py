"""Volunteer and nonprofit platform intelligence.

Volunteers often use real names for recognition and accountability.

Sources:
  1. VolunteerMatch (keyless!):
     GET https://www.volunteermatch.org/volunteers/{handle}
     Volunteer profiles with real name + location + organizations

  2. Idealist (keyless!):
     GET https://www.idealist.org/en/profile/{handle}
     Nonprofit job/volunteer platform — real name!

  3. JustGiving (fundraising — keyless!):
     GET https://www.justgiving.com/{handle}
     og:title: "{Full Name} - JustGiving" ← REAL NAME!
     Fundraising pages show real name + location + cause

  4. GoFundMe (keyless!):
     GET https://www.gofundme.com/f/{handle}
     og:title: "{Campaign Name}" (not necessarily real name)
     Organizer name visible in page

  5. GlobalGiving (keyless!):
     GET https://www.globalgiving.org/dy/p/{handle}
     Nonprofit platform

  6. Charity Navigator (keyless!):
     For organizations not individuals

  7. Catchafire (requires auth) — SKIP

  8. All for Good (keyless!):
     Volunteer search engine — no profile URLs

  9. Neighborly (keyless!):
     Civic engagement platform

  10. Change.org (petition platform — keyless!):
       GET https://www.change.org/p/{slug}
       Petition creator: real name!

  11. Care2 (petitions — keyless!):
       GET https://www.care2.com/c2c/{handle}
       Real name in petition pages

  12. Patreon (crowdfunding — keyless!):
       GET https://www.patreon.com/{handle}
       og:title: "{Full Name} | Creating X" ← REAL NAME + CONTENT TYPE!
       og:description: patron count + earnings range!

  13. Ko-fi (keyless!):
       GET https://ko-fi.com/{handle}
       og:title: "{Full Name} - Ko-fi" ← REAL NAME!

  14. Buy Me a Coffee (keyless!):
       GET https://www.buymeacoffee.com/{handle}
       og:title: "{Full Name}" ← REAL NAME!

  15. OpenCollective (keyless!):
       GET https://opencollective.com/{handle}
       og:title: "{Full Name} - Open Collective" ← REAL NAME!
       Also: GitHub, Twitter, website links!

STRATEGY: Patreon (real name + creator type!), Ko-fi, Buy Me a Coffee, Open Collective, JustGiving
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def volunteer_nonprofit_intel(client: Client, seed: str) -> ModuleResult:
    """Volunteer/nonprofit intel: Patreon (real name + creator type!), Ko-fi, OpenCollective."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="volunteer_nonprofit_intel: no handle")

    findings: list[Finding] = []

    # 1. Patreon (real name + content type!)
    try:
        pt_resp = await client.get(
            "https://www.patreon.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pt_resp.status_code == 200:
            html = pt_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            pt_name_m = re.match(r'^(.+?)\s*\|\s*(Creating|is creating)', og_title, re.IGNORECASE)
            pt_name = pt_name_m.group(1).strip() if pt_name_m else re.sub(r'\s*[-–|]\s*Patreon.*$', '', og_title).strip()

            if pt_name and pt_name.lower() != handle.lower() and "patreon" not in pt_name.lower():
                findings.append(Finding(
                    kind="identity", source="volunteer_nonprofit_intel",
                    title="Patreon: @" + handle + " → " + pt_name,
                    url="https://www.patreon.com/" + handle,
                    snippet="Patreon: handle=" + handle
                            + " name=" + pt_name
                            + (" (" + og_desc[:40] + ")" if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "patreon",
                          "value": handle,
                          "real_name": pt_name},
                ))
    except Exception:
        pass

    # 2. Ko-fi (real name!)
    try:
        kofi_resp = await client.get(
            "https://ko-fi.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if kofi_resp.status_code == 200:
            html2 = kofi_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            kofi_name = re.sub(r'\s*[-–]\s*Ko-fi.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if kofi_name and kofi_name.lower() != handle.lower() and "ko-fi" not in kofi_name.lower():
                findings.append(Finding(
                    kind="identity", source="volunteer_nonprofit_intel",
                    title="Ko-fi: @" + handle + " → " + kofi_name,
                    url="https://ko-fi.com/" + handle,
                    snippet="Ko-fi: handle=" + handle + " name=" + kofi_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "kofi",
                          "value": handle,
                          "real_name": kofi_name},
                ))
    except Exception:
        pass

    # 3. Buy Me a Coffee (real name!)
    try:
        bmc_resp = await client.get(
            "https://www.buymeacoffee.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bmc_resp.status_code == 200:
            html3 = bmc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            bmc_name = re.sub(r'\s*[-–]\s*(Buy Me a Coffee|BMC).*$', '', og_title3, flags=re.IGNORECASE).strip()

            if bmc_name and bmc_name.lower() != handle.lower() and "coffee" not in bmc_name.lower():
                findings.append(Finding(
                    kind="identity", source="volunteer_nonprofit_intel",
                    title="Buy Me a Coffee: @" + handle + " → " + bmc_name,
                    url="https://www.buymeacoffee.com/" + handle,
                    snippet="BMAC: handle=" + handle + " name=" + bmc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "buymeacoffee",
                          "value": handle,
                          "real_name": bmc_name},
                ))
    except Exception:
        pass

    # 4. Open Collective (real name + social links!)
    try:
        oc_resp = await client.get(
            "https://opencollective.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if oc_resp.status_code == 200:
            html4 = oc_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            oc_name = re.sub(r'\s*[-–]\s*Open Collective.*$', '', og_title4, flags=re.IGNORECASE).strip()

            if oc_name and oc_name.lower() != handle.lower() and "collective" not in oc_name.lower():
                findings.append(Finding(
                    kind="identity", source="volunteer_nonprofit_intel",
                    title="OpenCollective: @" + handle + " → " + oc_name,
                    url="https://opencollective.com/" + handle,
                    snippet="OpenCollective: handle=" + handle + " name=" + oc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "opencollective",
                          "value": handle,
                          "real_name": oc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="volunteer_nonprofit_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
