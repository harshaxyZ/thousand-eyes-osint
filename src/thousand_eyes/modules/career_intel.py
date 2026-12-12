"""Career and professional platform intelligence — job boards, portfolios, CVs.

Professionals post CVs and portfolios that reveal full identity details.

Sources:
  1. Indeed (keyless!):
     GET https://www.indeed.com/r/{handle}
     Resume profiles are sometimes public

  2. Glassdoor (keyless!):
     Employee reviews sometimes visible

  3. Hired.com (keyless!):
     GET https://hired.com/talent/{handle}

  4. Stack Overflow jobs (keyless!):
     Not easily findable by handle

  5. GitHub Pages (keyless!):
     GET https://{handle}.github.io
     Often has portfolio/CV with real name!

  6. LinkedIn (blocked) — SKIP

  7. Xing (keyless! — already in regional_social_intel.py for German):
     Already covered

  8. Speakerdeck (keyless!):
     GET https://speakerdeck.com/{handle}
     og:title: "{Full Name} - Speaker Deck" ← REAL NAME!
     (Developers/speakers often use Speakerdeck for presentations)

  9. SlideShare (keyless!):
     GET https://www.slideshare.net/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     (Professional presentation platform)

  10. Notist (keyless!):
       GET https://noti.st/{handle}
       og:title: "{Full Name} - Notist" ← REAL NAME!
       Conference speaker platform

  11. Sessionize (keyless!):
       GET https://sessionize.com/{handle}
       Conference session platform, often with real bio + photo

  12. PaperCall.io (keyless!):
       Conference speaking applications

  13. Resume.io / Canva/Resumé:
       Not searchable

  14. VisualCV (keyless!):
       GET https://www.visualcv.com/{handle}
       og:title: "{Full Name}" ← REAL NAME!

STRATEGY: Speakerdeck (real name!), SlideShare (real name!), Notist (real name!), GitHub Pages
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def career_intel(client: Client, seed: str) -> ModuleResult:
    """Career intel: Speakerdeck (real name!), SlideShare (real name!), Notist (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="career_intel: no handle")

    findings: list[Finding] = []

    # 1. Speakerdeck (real name!)
    try:
        sd_resp = await client.get(
            "https://speakerdeck.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sd_resp.status_code == 200:
            html = sd_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # "Full Name - Speaker Deck"
            sd_name = re.sub(r'\s*[-–]\s*Speaker\s*Deck.*$', '', og_title, flags=re.IGNORECASE).strip()

            if sd_name and sd_name.lower() != handle.lower() and "speaker" not in sd_name.lower():
                # Presentation count in desc
                talks_m = re.search(r'(\d+)\s+(?:talks?|presentations?)', og_desc, re.IGNORECASE)
                talks = talks_m.group(1) if talks_m else ""

                findings.append(Finding(
                    kind="identity", source="career_intel",
                    title="Speakerdeck: @" + handle + " → " + sd_name
                          + (" (" + talks + " talks)" if talks else ""),
                    url="https://speakerdeck.com/" + handle,
                    snippet="Speakerdeck: handle=" + handle
                            + " name=" + sd_name
                            + (" talks=" + talks if talks else "")
                            + (" bio=" + og_desc[:40] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "speakerdeck",
                          "value": handle,
                          "real_name": sd_name},
                ))
    except Exception:
        pass

    # 2. SlideShare (real name!)
    try:
        ss_resp = await client.get(
            "https://www.slideshare.net/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ss_resp.status_code == 200:
            html2 = ss_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            ss_name = re.sub(r'\s*[-–|]\s*(SlideShare)?.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ss_name and ss_name.lower() != handle.lower() and "slideshare" not in ss_name.lower():
                findings.append(Finding(
                    kind="identity", source="career_intel",
                    title="SlideShare: @" + handle + " → " + ss_name,
                    url="https://www.slideshare.net/" + handle,
                    snippet="SlideShare: handle=" + handle + " name=" + ss_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "slideshare",
                          "value": handle,
                          "real_name": ss_name},
                ))
    except Exception:
        pass

    # 3. Notist (speaker platform, real name!)
    try:
        notist_resp = await client.get(
            "https://noti.st/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if notist_resp.status_code == 200:
            html3 = notist_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            notist_name = re.sub(r'\s*[-–]\s*Notist.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if notist_name and notist_name.lower() != handle.lower() and "notist" not in notist_name.lower():
                findings.append(Finding(
                    kind="identity", source="career_intel",
                    title="Notist: @" + handle + " → " + notist_name,
                    url="https://noti.st/" + handle,
                    snippet="Notist: handle=" + handle + " name=" + notist_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "notist",
                          "value": handle,
                          "real_name": notist_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="career_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
