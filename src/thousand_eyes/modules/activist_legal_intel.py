"""Activist, legal professional, and civil society platform intelligence.

Lawyers, activists, and civil society actors expose real names and affiliations.

Sources:
  1. Avvo (lawyer profiles — keyless! — real name!):
     GET https://www.avvo.com/attorneys/{handle}
     og:title: "{Full Name} - Avvo" ← REAL NAME!
     Shows: bar number, specialty, reviews

  2. Martindale (lawyer — keyless! — real name!):
     GET https://www.martindale.com/attorney/{handle}
     og:title: "{Full Name} - Martindale" ← REAL NAME!

  3. Justia (lawyer — keyless! — real name!):
     GET https://lawyers.justia.com/lawyer/{handle}
     og:title: "{Full Name} - Justia Lawyers" ← REAL NAME!

  4. FindLaw (keyless! — real name!):
     GET https://www.findlaw.com/company/{handle}/firm.html

  5. Rating.law (keyless!):
     GET https://rating.law/user/{handle}

  6. MuckRock (keyless! — real name!):
     GET https://www.muckrock.com/accounts/profile/{handle}
     og:title: "{Full Name} - MuckRock" ← REAL NAME!
     Shows: FOIA requests filed! (transparency activist)

  7. PACER (federal court records — requires auth) — SKIP

  8. CourtListener (keyless! — real name!):
     GET https://www.courtlistener.com/docket/?party_name={handle}

  9. ACLU (keyless!):
     Not profile-based

  10. Change.org (already in social_activism_intel.py) — SKIP

  11. CitizenLab (keyless!):
       Not profile-based

  12. Yelp (lawyer search — keyless!):
       Not profile-based by username

  13. Law.com (keyless!):
       GET https://www.law.com/member/{handle}

  14. Super Lawyers (keyless! — real name!):
       GET https://www.superlawyers.com/all/lawyer/{handle}
       og:title: "{Full Name} - Super Lawyers" ← REAL NAME!
       Shows: practice areas, education, bar

STRATEGY: Avvo (real name + bar + specialty!), MuckRock (real name + FOIA requests!),
          Super Lawyers (real name + education!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def activist_legal_intel(client: Client, seed: str) -> ModuleResult:
    """Legal/activist intel: Avvo (real name!), MuckRock (real name!), Super Lawyers."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="activist_legal_intel: no handle")

    findings: list[Finding] = []

    # 1. Avvo lawyer profile (real name + bar!)
    try:
        av_resp = await client.get(
            "https://www.avvo.com/attorneys/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if av_resp.status_code == 200:
            html = av_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            av_name = re.sub(r'\s*[-–]\s*Avvo.*$', '', og_title, flags=re.IGNORECASE).strip()

            if av_name and av_name.lower() != handle.lower() and "avvo" not in av_name.lower():
                findings.append(Finding(
                    kind="identity", source="activist_legal_intel",
                    title="Avvo: @" + handle + " → " + av_name,
                    url="https://www.avvo.com/attorneys/" + handle,
                    snippet="Avvo attorney: handle=" + handle + " name=" + av_name + " [bar + specialty]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "avvo",
                          "value": handle, "real_name": av_name},
                ))
    except Exception:
        pass

    # 2. MuckRock FOIA (real name + FOIA requests!)
    try:
        mr_resp = await client.get(
            "https://www.muckrock.com/accounts/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mr_resp.status_code == 200:
            html2 = mr_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            mr_name = re.sub(r'\s*[-–]\s*MuckRock.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if mr_name and mr_name.lower() != handle.lower() and "muckrock" not in mr_name.lower():
                findings.append(Finding(
                    kind="identity", source="activist_legal_intel",
                    title="MuckRock: @" + handle + " → " + mr_name,
                    url="https://www.muckrock.com/accounts/profile/" + handle,
                    snippet="MuckRock: handle=" + handle + " name=" + mr_name + " [FOIA requests filed = transparency activist]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "muckrock",
                          "value": handle, "real_name": mr_name},
                ))
    except Exception:
        pass

    # 3. Super Lawyers (real name + education + practice area!)
    try:
        sl_resp = await client.get(
            "https://www.superlawyers.com/all/lawyer/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sl_resp.status_code == 200:
            html3 = sl_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            sl_name = re.sub(r'\s*[-–]\s*Super\s*Lawyers.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if sl_name and sl_name.lower() != handle.lower() and "super" not in sl_name.lower():
                findings.append(Finding(
                    kind="identity", source="activist_legal_intel",
                    title="Super Lawyers: @" + handle + " → " + sl_name,
                    url="https://www.superlawyers.com/all/lawyer/" + handle,
                    snippet="Super Lawyers: handle=" + handle + " name=" + sl_name + " [education + practice area]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "superlawyers",
                          "value": handle, "real_name": sl_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="activist_legal_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
