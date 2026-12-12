"""Tech news, media outlet, and journalism platform intelligence.

Tech journalists and writers expose real identities through media platforms.

Sources:
  1. The Verge (keyless! — real name!):
     GET https://www.theverge.com/authors/{handle}
     og:title: "{Full Name} - The Verge" ← REAL NAME!
     Shows: articles, beats covered
  2. Wired (keyless! — real name!):
     GET https://www.wired.com/author/{handle}
     og:title: "{Full Name} - WIRED" ← REAL NAME!
     Shows: articles, tech journalism
  3. Ars Technica (keyless! — real name!):
     GET https://arstechnica.com/author/{handle}
     og:title: "{Full Name} - Ars Technica" ← REAL NAME!
     Shows: articles, beats covered
  4. CNET (keyless! — real name!):
     GET https://www.cnet.com/profiles/{handle}
     og:title: "{Full Name} - CNET" ← REAL NAME!
  5. ZDNet (keyless! — real name!):
     GET https://www.zdnet.com/author/{handle}
     og:title: "{Full Name} - ZDNet" ← REAL NAME!
  6. Engadget (keyless! — real name!):
     GET https://www.engadget.com/author/{handle}
     og:title: "{Full Name} - Engadget" ← REAL NAME!
  7. Mashable (keyless! — real name!):
     GET https://mashable.com/author/{handle}
     og:title: "{Full Name} - Mashable" ← REAL NAME!
  8. Gizmodo (keyless! — real name!):
     GET https://gizmodo.com/author/{handle}
     og:title: "{Full Name} - Gizmodo" ← REAL NAME!
  9. Lifehacker (keyless! — real name!):
     GET https://lifehacker.com/author/{handle}
     og:title: "{Full Name} - Lifehacker" ← REAL NAME!
  10. Tom's Guide (keyless! — real name!):
       GET https://www.tomsguide.com/author/{handle}
       og:title: "{Full Name} - Tom's Guide" ← REAL NAME!
  11. PCMag (keyless! — real name!):
       GET https://www.pcmag.com/author/{handle}
       og:title: "{Full Name} - PCMag" ← REAL NAME!
  12. TechRadar (keyless! — real name!):
       GET https://www.techradar.com/author/{handle}
       og:title: "{Full Name} - TechRadar" ← REAL NAME!

STRATEGY: The Verge (real name!), Wired (real name!), Ars Technica (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def tech_news_intel(client: Client, seed: str) -> ModuleResult:
    """Tech news intel: The Verge (real name!), Wired (real name!), Ars Technica (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tech_news_intel: no handle")

    findings: list[Finding] = []

    # 1. The Verge (real name + beats!)
    try:
        tv_resp = await client.get(
            "https://www.theverge.com/authors/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tv_resp.status_code == 200:
            html = tv_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            tv_name = re.sub(r'\s*[-–]\s*The\s*Verge.*$', '', og_title, flags=re.IGNORECASE).strip()

            if tv_name and tv_name.lower() != handle.lower() and "verge" not in tv_name.lower():
                findings.append(Finding(
                    kind="identity", source="tech_news_intel",
                    title="The Verge: @" + handle + " → " + tv_name,
                    url="https://www.theverge.com/authors/" + handle,
                    snippet="The Verge: handle=" + handle + " name=" + tv_name + " [tech journalist]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "the_verge",
                          "value": handle, "real_name": tv_name},
                ))
    except Exception:
        pass

    # 2. Wired (real name!)
    try:
        wd_resp = await client.get(
            "https://www.wired.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wd_resp.status_code == 200:
            html2 = wd_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            wd_name = re.sub(r'\s*[-–]\s*WIRED.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if wd_name and wd_name.lower() != handle.lower() and "wired" not in wd_name.lower():
                findings.append(Finding(
                    kind="identity", source="tech_news_intel",
                    title="WIRED: @" + handle + " → " + wd_name,
                    url="https://www.wired.com/author/" + handle,
                    snippet="WIRED: handle=" + handle + " name=" + wd_name + " [tech journalist]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "wired",
                          "value": handle, "real_name": wd_name},
                ))
    except Exception:
        pass

    # 3. Ars Technica (real name!)
    try:
        at_resp = await client.get(
            "https://arstechnica.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if at_resp.status_code == 200:
            html3 = at_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            at_name = re.sub(r'\s*[-–]\s*Ars\s*Technica.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if at_name and at_name.lower() != handle.lower() and "ars" not in at_name.lower():
                findings.append(Finding(
                    kind="identity", source="tech_news_intel",
                    title="Ars Technica: @" + handle + " → " + at_name,
                    url="https://arstechnica.com/author/" + handle,
                    snippet="Ars Technica: handle=" + handle + " name=" + at_name + " [tech journalist]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "ars_technica",
                          "value": handle, "real_name": at_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="tech_news_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
