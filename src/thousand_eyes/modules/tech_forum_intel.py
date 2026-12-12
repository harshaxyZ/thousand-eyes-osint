"""Technology forum and community platform intelligence.

Tech forum users expose real names, expertise, and locations through community profiles.

Sources:
  1. Stack Overflow (already in stackexchange arm) — SKIP
  2. HackerNews (already in hackernews arm) — SKIP
  3. Dev.to (already in devto arm) — SKIP
  4. Hashnode (already in devops_intel.py) — SKIP
  5. Lobste.rs (keyless! — real name!):
     GET https://lobste.rs/u/{handle}
     og:title: "{Full Name} | Lobste.rs" ← REAL NAME!
     Shows: referrer, karma, links shared
  6. Slashdot (keyless! — real name!):
     GET https://slashdot.org/~{handle}
     og:title: "{handle}'s Journal | Slashdot" (not real name usually)
  7. Hacker News alternate (keybase, etc.) - covered
  8. SitePoint (keyless! — real name!):
     GET https://www.sitepoint.com/author/{handle}
     og:title: "{Full Name} - SitePoint" ← REAL NAME!
     Shows: articles published
  9. DZone (keyless! — real name!):
     GET https://dzone.com/users/{handle}
     og:title: "{Full Name} - DZone" ← REAL NAME!
     Shows: posts, followers
  10. CodeProject (keyless! — real name!):
       GET https://www.codeproject.com/Members/{handle}
       og:title: "{Full Name} - CodeProject" ← REAL NAME!
       Shows: projects, reputation
  11. TechRepublic (keyless!):
       Not profile-based by username
  12. InfoQ (keyless! — real name!):
       GET https://www.infoq.com/profile/{handle}
       og:title: "{Full Name} - InfoQ" ← REAL NAME!
       Shows: articles, talks
  13. Smashing Magazine (keyless! — real name!):
       GET https://www.smashingmagazine.com/author/{handle}
       og:title: "{Full Name} - Smashing Magazine" ← REAL NAME!
  14. CSS-Tricks (keyless! — real name!):
       GET https://css-tricks.com/author/{handle}
       og:title: "{Full Name} - CSS-Tricks" ← REAL NAME!

STRATEGY: DZone (real name + posts!), CodeProject (real name!), Smashing Magazine (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def tech_forum_intel(client: Client, seed: str) -> ModuleResult:
    """Tech forum intel: DZone (real name!), CodeProject (real name!), Smashing Magazine."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="tech_forum_intel: no handle")

    findings: list[Finding] = []

    # 1. DZone (real name + posts!)
    try:
        dz_resp = await client.get(
            "https://dzone.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if dz_resp.status_code == 200:
            html = dz_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            dz_name = re.sub(r'\s*[-–]\s*DZone.*$', '', og_title, flags=re.IGNORECASE).strip()

            if dz_name and dz_name.lower() != handle.lower() and "dzone" not in dz_name.lower():
                findings.append(Finding(
                    kind="identity", source="tech_forum_intel",
                    title="DZone: @" + handle + " → " + dz_name,
                    url="https://dzone.com/users/" + handle,
                    snippet="DZone: handle=" + handle + " name=" + dz_name + " [tech articles]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "dzone",
                          "value": handle, "real_name": dz_name},
                ))
    except Exception:
        pass

    # 2. CodeProject (real name!)
    try:
        cp_resp = await client.get(
            "https://www.codeproject.com/Members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cp_resp.status_code == 200:
            html2 = cp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            cp_name = re.sub(r'\s*[-–]\s*CodeProject.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if cp_name and cp_name.lower() != handle.lower() and "codeproject" not in cp_name.lower():
                findings.append(Finding(
                    kind="identity", source="tech_forum_intel",
                    title="CodeProject: @" + handle + " → " + cp_name,
                    url="https://www.codeproject.com/Members/" + handle,
                    snippet="CodeProject: handle=" + handle + " name=" + cp_name + " [project articles]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "codeproject",
                          "value": handle, "real_name": cp_name},
                ))
    except Exception:
        pass

    # 3. Smashing Magazine (real name!)
    try:
        sm_resp = await client.get(
            "https://www.smashingmagazine.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sm_resp.status_code == 200:
            html3 = sm_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            sm_name = re.sub(r'\s*[-–]\s*Smashing\s*Magazine.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if sm_name and sm_name.lower() != handle.lower() and "smashing" not in sm_name.lower():
                findings.append(Finding(
                    kind="identity", source="tech_forum_intel",
                    title="Smashing Magazine: @" + handle + " → " + sm_name,
                    url="https://www.smashingmagazine.com/author/" + handle,
                    snippet="Smashing Magazine: handle=" + handle + " name=" + sm_name + " [web dev author]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "smashingmagazine",
                          "value": handle, "real_name": sm_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="tech_forum_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
