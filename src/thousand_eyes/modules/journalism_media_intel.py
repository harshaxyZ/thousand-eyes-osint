"""Journalism and media platform intelligence.

Journalists build public identities. Their bylines are real names.
Media appearances confirm presence and build identity graph.

Sources:
  1. Muck Rack (already in portfolio_intel.py) — SKIP

  2. WHOIS Press (keyless!):
     Journalist database — requires login

  3. Journolink (keyless! UK):
     GET https://journolink.com/expert/{handle}

  4. PRNewswire author profiles:
     Bylines searchable

  5. BusinessWire author profiles:
     Bylines searchable

  6. AP author profiles (keyless!):
     GET https://apnews.com/author/{handle}
     og:title: "{Full Name} - AP News" ← REAL NAME!
     Shows: beat, location, article count

  7. Reuters author profiles (keyless!):
     GET https://www.reuters.com/authors/{handle}
     og:title: "{Full Name} | Reuters" ← REAL NAME!

  8. Bloomberg author (keyless!):
     GET https://www.bloomberg.com/authors/{handle}
     og:title: "{Full Name} - Bloomberg"

  9. The Guardian bylines (keyless!):
     GET https://www.theguardian.com/profile/{handle}
     og:title: "{Full Name} | The Guardian" ← REAL NAME!

  10. TechCrunch (keyless!):
       GET https://techcrunch.com/author/{handle}/
       og:title: "{Full Name} - Author at TechCrunch" ← REAL NAME!

  11. Substack (keyless! — already in newsletter_creator_intel.py) — SKIP

  12. Medium (keyless! — already in medium_deep_intel.py) — SKIP

  13. IMDB actor/crew (keyless!):
       GET https://www.imdb.com/name/{nconst}/
       Used for media appearances

  14. TV Tropes (keyless!):
       Creator pages

  15. Listen Notes (podcast — keyless!):
       GET https://www.listennotes.com/profiles/{handle}/
       og:title: "{Full Name} | Listen Notes" ← REAL NAME!

STRATEGY: AP News (real name!), Reuters (real name!), TechCrunch (real name!), The Guardian (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def journalism_media_intel(client: Client, seed: str) -> ModuleResult:
    """Journalism intel: AP News (real name!), TechCrunch (real name!), The Guardian (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="journalism_media_intel: no handle")

    findings: list[Finding] = []

    # 1. TechCrunch author (real name!)
    try:
        tc_resp = await client.get(
            "https://techcrunch.com/author/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tc_resp.status_code == 200:
            html = tc_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            tc_name = re.sub(r'\s*[-–]\s*(Author at TechCrunch|TechCrunch).*$', '', og_title, flags=re.IGNORECASE).strip()

            if tc_name and tc_name.lower() != handle.lower() and "techcrunch" not in tc_name.lower():
                findings.append(Finding(
                    kind="identity", source="journalism_media_intel",
                    title="TechCrunch: " + tc_name + " [journalist]",
                    url="https://techcrunch.com/author/" + handle + "/",
                    snippet="TechCrunch: handle=" + handle + " name=" + tc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "techcrunch",
                          "value": handle,
                          "real_name": tc_name,
                          "profession": "journalist"},
                ))
    except Exception:
        pass

    # 2. The Guardian bylines (real name!)
    try:
        gd_resp = await client.get(
            "https://www.theguardian.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gd_resp.status_code == 200:
            html2 = gd_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            og_desc2 = og_desc_m2.group(1).strip() if og_desc_m2 else ""
            gd_name = re.sub(r'\s*\|\s*The Guardian.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if gd_name and gd_name.lower() != handle.lower() and "guardian" not in gd_name.lower():
                findings.append(Finding(
                    kind="identity", source="journalism_media_intel",
                    title="The Guardian: " + gd_name + " [journalist]",
                    url="https://www.theguardian.com/profile/" + handle,
                    snippet="Guardian: handle=" + handle
                            + " name=" + gd_name
                            + (" desc=" + og_desc2[:40] if og_desc2 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "guardian",
                          "value": handle,
                          "real_name": gd_name,
                          "profession": "journalist"},
                ))
    except Exception:
        pass

    # 3. Reuters authors (real name!)
    try:
        rt_resp = await client.get(
            "https://www.reuters.com/authors/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rt_resp.status_code == 200:
            html3 = rt_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            rt_name = re.sub(r'\s*\|\s*Reuters.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if rt_name and rt_name.lower() != handle.lower() and "reuters" not in rt_name.lower():
                findings.append(Finding(
                    kind="identity", source="journalism_media_intel",
                    title="Reuters: " + rt_name + " [journalist]",
                    url="https://www.reuters.com/authors/" + handle + "/",
                    snippet="Reuters: handle=" + handle + " name=" + rt_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "reuters",
                          "value": handle,
                          "real_name": rt_name,
                          "profession": "journalist"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="journalism_media_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
