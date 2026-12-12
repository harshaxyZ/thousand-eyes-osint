"""Architecture, interior design, and visual arts platform intelligence.

Architects and designers expose real names, portfolios, and firms through design platforms.

Sources:
  1. Houzz (keyless! — real name!):
     GET https://www.houzz.com/professionals/{handle}
     og:title: "{Full Name} - Houzz" ← REAL NAME!
     Shows: location, reviews, firm name

  2. ArchDaily (keyless! — real name!):
     GET https://www.archdaily.com/users/{handle}
     og:title: "{Full Name} - ArchDaily" ← REAL NAME!
     Shows: location, firm

  3. Architizer (keyless! — real name!):
     GET https://architizer.com/u/{handle}
     og:title: "{Full Name} - Architizer" ← REAL NAME!
     Shows: firm, location

  4. Pinterest (already in handle_cross_platform_intel.py) — SKIP

  5. Canva (keyless!):
     Profiles not publicly browsable by username

  6. Adobe Behance (already in art_design_intel.py) — SKIP

  7. Dribbble (already in art_design_intel.py) — SKIP

  8. Cargo (keyless! — real name!):
     GET https://cargo.site/{handle}
     Subdomain or path-based portfolio

  9. Format (keyless!):
     Profiles not at standard URLs

  10. Squarespace (keyless!):
       Profiles not at standard URLs

  11. Wix (keyless!):
       Profiles not at standard URLs

  12. VSCO (already in dating_social_intel.py) — SKIP

  13. 99designs (keyless! — real name!):
       GET https://99designs.com/profiles/{handle}
       og:title: "{Full Name} | 99designs" ← REAL NAME!
       Shows: skills, hourly rate

  14. Fiverrr (keyless! — real name!):
       GET https://www.fiverr.com/{handle}
       og:title: "{handle} | Fiverr" (not real name usually)
       But seller description often has real name

  15. Toptal (keyless! — real name!):
       GET https://www.toptal.com/resume/{handle}
       og:title: "{Full Name} - Toptal" ← REAL NAME!
       Shows: skills, education, hourly rate

STRATEGY: Houzz (real name + firm!), 99designs (real name + skills!), Toptal (real name + rate!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def architecture_design_intel(client: Client, seed: str) -> ModuleResult:
    """Architecture/design intel: Houzz (real name!), 99designs (real name!), Toptal (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="architecture_design_intel: no handle")

    findings: list[Finding] = []

    # 1. Houzz (real name + firm + location!)
    try:
        hz_resp = await client.get(
            "https://www.houzz.com/professionals/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hz_resp.status_code == 200:
            html = hz_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            hz_name = re.sub(r'\s*[-–]\s*Houzz.*$', '', og_title, flags=re.IGNORECASE).strip()

            if hz_name and hz_name.lower() != handle.lower() and "houzz" not in hz_name.lower():
                findings.append(Finding(
                    kind="identity", source="architecture_design_intel",
                    title="Houzz: @" + handle + " → " + hz_name,
                    url="https://www.houzz.com/professionals/" + handle,
                    snippet="Houzz: handle=" + handle + " name=" + hz_name + " [architecture/design firm]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "houzz",
                          "value": handle, "real_name": hz_name},
                ))
    except Exception:
        pass

    # 2. 99designs (real name + skills!)
    try:
        nd_resp = await client.get(
            "https://99designs.com/profiles/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if nd_resp.status_code == 200:
            html2 = nd_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            nd_name = re.sub(r'\s*\|\s*99designs.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if nd_name and nd_name.lower() != handle.lower() and "99designs" not in nd_name.lower():
                findings.append(Finding(
                    kind="identity", source="architecture_design_intel",
                    title="99designs: @" + handle + " → " + nd_name,
                    url="https://99designs.com/profiles/" + handle,
                    snippet="99designs: handle=" + handle + " name=" + nd_name + " [designer + skills]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "99designs",
                          "value": handle, "real_name": nd_name},
                ))
    except Exception:
        pass

    # 3. Toptal (real name + rate + education!)
    try:
        tp_resp = await client.get(
            "https://www.toptal.com/resume/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if tp_resp.status_code == 200:
            html3 = tp_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            tp_name = re.sub(r'\s*[-–]\s*Toptal.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if tp_name and tp_name.lower() != handle.lower() and "toptal" not in tp_name.lower():
                findings.append(Finding(
                    kind="identity", source="architecture_design_intel",
                    title="Toptal: @" + handle + " → " + tp_name,
                    url="https://www.toptal.com/resume/" + handle,
                    snippet="Toptal: handle=" + handle + " name=" + tp_name + " [skills + hourly rate]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "toptal",
                          "value": handle, "real_name": tp_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="architecture_design_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
