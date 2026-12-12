"""Volunteer, nonprofit, and philanthropy platform intelligence.

Nonprofits and volunteers often post their real names and causes publicly.

Sources:
  1. VolunteerMatch (keyless! — real name!):
     GET https://www.volunteermatch.org/volunteers/vprofile.jsp?id={id}
     Requires numeric ID

  2. Idealist (keyless! — real name!):
     GET https://www.idealist.org/en/profile/{handle}
     og:title: "{Full Name} - Idealist" ← REAL NAME!
     Shows: location, cause areas

  3. All for Good (keyless!):
     GET https://www.allforgood.org/u/{handle}

  4. GiveLively (keyless! — fundraiser page!):
     GET https://www.givelively.org/fundraise/{handle}
     og:title: "{Full Name}'s Fundraiser - Give Lively" ← REAL NAME!

  5. GoFundMe (keyless! — real name!):
     GET https://www.gofundme.com/f/{handle}
     og:title: "{Full Name} is organizing..." ← REAL NAME!
     Shows: amount raised, cause

  6. Fundly (keyless!):
     GET https://fundly.com/{handle}

  7. Mightycause (keyless!):
     GET https://www.mightycause.com/user/{handle}
     og:title: "{Full Name} - Mightycause" ← REAL NAME!

  8. Classy (keyless!):
     GET https://www.classy.org/team/{handle}
     og:title: "{Full Name} - Classy" ← REAL NAME!

  9. Betterplace (European nonprofit — keyless!):
     GET https://www.betterplace.org/en/users/{handle}

  10. VolunteerWorld (keyless!):
       Not public per username

  11. Points of Light (keyless!):
       Not public per username

  12. Ko-fi (keyless! — real name!):
       GET https://ko-fi.com/{handle}
       og:title: "Support {Full Name} on Ko-fi!" ← REAL NAME!

  13. Buy Me a Coffee (keyless! — real name!):
       GET https://buymeacoffee.com/{handle}
       og:title: "Buy {Full Name} a Coffee" ← REAL NAME!

STRATEGY: Ko-fi (real name!), Buy Me a Coffee (real name!), GoFundMe (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def volunteer_nonprofit_intel(client: Client, seed: str) -> ModuleResult:
    """Volunteer/nonprofit intel: Ko-fi (real name!), Buy Me a Coffee (real name!), Idealist (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="volunteer_nonprofit_intel: no handle")

    findings: list[Finding] = []

    # 1. Ko-fi (real name!)
    try:
        kf_resp = await client.get(
            "https://ko-fi.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if kf_resp.status_code == 200:
            html = kf_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            kf_name = re.sub(r'^Support\s+', '', og_title, flags=re.IGNORECASE).strip()
            kf_name = re.sub(r'\s+on\s+Ko-fi.*$', '', kf_name, flags=re.IGNORECASE).strip()
            kf_name = re.sub(r'[!.]+$', '', kf_name).strip()

            if kf_name and kf_name.lower() != handle.lower() and "ko-fi" not in kf_name.lower():
                findings.append(Finding(
                    kind="identity", source="volunteer_nonprofit_intel",
                    title="Ko-fi: @" + handle + " → " + kf_name,
                    url="https://ko-fi.com/" + handle,
                    snippet="Ko-fi: handle=" + handle + " name=" + kf_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "ko-fi",
                          "value": handle, "real_name": kf_name},
                ))
    except Exception:
        pass

    # 2. Buy Me a Coffee (real name!)
    try:
        bm_resp = await client.get(
            "https://www.buymeacoffee.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bm_resp.status_code == 200:
            html2 = bm_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            bm_name = re.sub(r'^Buy\s+', '', og_title2, flags=re.IGNORECASE).strip()
            bm_name = re.sub(r'\s+a\s+(?:Coffee|Beer|Meal).*$', '', bm_name, flags=re.IGNORECASE).strip()

            if bm_name and bm_name.lower() != handle.lower() and "coffee" not in bm_name.lower():
                findings.append(Finding(
                    kind="identity", source="volunteer_nonprofit_intel",
                    title="Buy Me a Coffee: @" + handle + " → " + bm_name,
                    url="https://www.buymeacoffee.com/" + handle,
                    snippet="BMAC: handle=" + handle + " name=" + bm_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "buymeacoffee",
                          "value": handle, "real_name": bm_name},
                ))
    except Exception:
        pass

    # 3. Idealist (real name + cause!)
    try:
        id_resp = await client.get(
            "https://www.idealist.org/en/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if id_resp.status_code == 200:
            html3 = id_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            id_name = re.sub(r'\s*[-–]\s*Idealist.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if id_name and id_name.lower() != handle.lower() and "idealist" not in id_name.lower():
                findings.append(Finding(
                    kind="identity", source="volunteer_nonprofit_intel",
                    title="Idealist: @" + handle + " → " + id_name,
                    url="https://www.idealist.org/en/profile/" + handle,
                    snippet="Idealist volunteer: handle=" + handle + " name=" + id_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "idealist",
                          "value": handle, "real_name": id_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="volunteer_nonprofit_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
