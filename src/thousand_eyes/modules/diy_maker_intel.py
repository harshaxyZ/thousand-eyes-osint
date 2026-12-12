"""DIY, maker, and craft platform intelligence.

Makers and crafters expose real names and skills on project-sharing platforms.

Sources:
  1. Instructables (keyless! — real name!):
     GET https://www.instructables.com/member/{handle}
     og:title: "{handle} instructables member" (not real name usually)
     But profile page may have displayName

  2. Hackster.io (keyless! — real name!):
     GET https://www.hackster.io/{handle}
     og:title: "{Full Name} - Hackster.io" ← REAL NAME!
     Shows: projects, skills, location

  3. Thingiverse (keyless! — real name!):
     GET https://www.thingiverse.com/{handle}
     og:title: "{handle} - Thingiverse" (handle only usually)

  4. Printables (keyless! — real name!):
     GET https://www.printables.com/@{handle}
     og:title: "{Full Name} - Printables" ← REAL NAME!
     Shows: 3D models, printers, location

  5. MyMiniFactory (keyless! — real name!):
     GET https://www.myminifactory.com/users/{handle}
     og:title: "{Full Name} | MyMiniFactory" ← REAL NAME!

  6. Cults3D (keyless! — real name!):
     GET https://cults3d.com/en/users/{handle}/creations
     og:title: "{Full Name} - 3D designs - Cults" ← REAL NAME!

  7. YouMagine (keyless!):
     Not publicly browsable

  8. GrabCAD (keyless! — real name!):
     GET https://grabcad.com/library?search={handle}
     GET https://grabcad.com/{handle}/activity
     og:title: "{Full Name} - GrabCAD" ← REAL NAME!
     Shows: CAD models, company

  9. Fab365 (keyless!):
     GET https://fab365.net/items/user/{handle}

  10. Thangs (keyless! — real name!):
       GET https://thangs.com/designer/{handle}
       og:title: "{Full Name} - Thangs" ← REAL NAME!

STRATEGY: Hackster.io (real name + skills!), Printables (real name!), Thangs (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def diy_maker_intel(client: Client, seed: str) -> ModuleResult:
    """DIY/maker intel: Hackster.io (real name!), Printables (real name!), GrabCAD (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="diy_maker_intel: no handle")

    findings: list[Finding] = []

    # 1. Hackster.io (real name + skills!)
    try:
        hk_resp = await client.get(
            "https://www.hackster.io/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hk_resp.status_code == 200:
            html = hk_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            hk_name = re.sub(r'\s*[-–]\s*Hackster.*$', '', og_title, flags=re.IGNORECASE).strip()

            if hk_name and hk_name.lower() != handle.lower() and "hackster" not in hk_name.lower():
                findings.append(Finding(
                    kind="identity", source="diy_maker_intel",
                    title="Hackster.io: @" + handle + " → " + hk_name,
                    url="https://www.hackster.io/" + handle,
                    snippet="Hackster.io: handle=" + handle + " name=" + hk_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "hackster",
                          "value": handle, "real_name": hk_name},
                ))
    except Exception:
        pass

    # 2. Printables 3D printing (real name!)
    try:
        pr_resp = await client.get(
            "https://www.printables.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pr_resp.status_code == 200:
            html2 = pr_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            pr_name = re.sub(r'\s*[-–]\s*Printables.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if pr_name and pr_name.lower() != handle.lower() and "printables" not in pr_name.lower():
                findings.append(Finding(
                    kind="identity", source="diy_maker_intel",
                    title="Printables: @" + handle + " → " + pr_name,
                    url="https://www.printables.com/@" + handle,
                    snippet="Printables: handle=" + handle + " name=" + pr_name + " [3D printing models]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "printables",
                          "value": handle, "real_name": pr_name},
                ))
    except Exception:
        pass

    # 3. GrabCAD (real name + company!)
    try:
        gc_resp = await client.get(
            "https://grabcad.com/" + handle + "/activity",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gc_resp.status_code == 200:
            html3 = gc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            gc_name = re.sub(r'\s*[-–]\s*GrabCAD.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if gc_name and gc_name.lower() != handle.lower() and "grabcad" not in gc_name.lower():
                findings.append(Finding(
                    kind="identity", source="diy_maker_intel",
                    title="GrabCAD: @" + handle + " → " + gc_name,
                    url="https://grabcad.com/" + handle + "/activity",
                    snippet="GrabCAD: handle=" + handle + " name=" + gc_name + " [CAD designs + company]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "grabcad",
                          "value": handle, "real_name": gc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="diy_maker_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
