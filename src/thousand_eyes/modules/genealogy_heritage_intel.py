"""Genealogy, ancestry, and heritage platform intelligence.

Genealogists expose real identities and family connections through ancestry platforms.

Sources:
  1. Ancestry (keyless! — real name!):
     GET https://www.ancestry.com/member/profile/{handle}
     og:title: "{Full Name} - Ancestry" ← REAL NAME!
     Shows: family trees, DNA matches
  2. 23andMe (keyless!):
     Not publicly browsable by username
  3. MyHeritage (keyless! — real name!):
     GET https://www.myheritage.com/member/profile/{handle}
     og:title: "{Full Name} - MyHeritage" ← REAL NAME!
     Shows: family tree, DNA matches, real name!
  4. Findmypast (keyless!):
     Not profile-based by standard username
  5. FamilySearch (keyless! — real name!):
     GET https://www.familysearch.org/tree/person/details/{handle}
     Requires specific person ID
  6. WikiTree (keyless! — real name!):
     GET https://www.wikitree.com/wiki/{handle}
     og:title: "{Full Name} - WikiTree" ← REAL NAME!
     Shows: genealogy wiki, family connections!
  7. Geni.com (keyless! — real name!):
     GET https://www.geni.com/people/{handle}
     og:title: "{Full Name} - Geni" ← REAL NAME!
     Shows: family tree, relatives
  8. RootsWeb (keyless!):
     Not profile-based
  9. BillionGraves (keyless! — real name!):
     GET https://billiongraves.com/user/{handle}
     og:title: "{Full Name} - BillionGraves" ← REAL NAME!
     Shows: cemetery records transcribed

STRATEGY: WikiTree (real name + family!), Geni.com (real name + relatives!), BillionGraves
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def genealogy_heritage_intel(client: Client, seed: str) -> ModuleResult:
    """Genealogy intel: WikiTree (real name + family!), Geni.com (real name!), BillionGraves."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="genealogy_heritage_intel: no handle")

    findings: list[Finding] = []

    # 1. WikiTree (real name + family connections!)
    try:
        wt_resp = await client.get(
            "https://www.wikitree.com/wiki/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wt_resp.status_code == 200:
            html = wt_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            wt_name = re.sub(r'\s*[-–]\s*WikiTree.*$', '', og_title, flags=re.IGNORECASE).strip()

            if wt_name and wt_name.lower() != handle.lower() and "wikitree" not in wt_name.lower():
                findings.append(Finding(
                    kind="identity", source="genealogy_heritage_intel",
                    title="WikiTree: @" + handle + " → " + wt_name,
                    url="https://www.wikitree.com/wiki/" + handle,
                    snippet="WikiTree: handle=" + handle + " name=" + wt_name + " [genealogy + family connections]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "wikitree",
                          "value": handle, "real_name": wt_name},
                ))
    except Exception:
        pass

    # 2. Geni.com (real name + relatives!)
    try:
        gn_resp = await client.get(
            "https://www.geni.com/people/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gn_resp.status_code == 200:
            html2 = gn_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            gn_name = re.sub(r'\s*[-–]\s*Geni.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if gn_name and gn_name.lower() != handle.lower() and "geni" not in gn_name.lower():
                findings.append(Finding(
                    kind="identity", source="genealogy_heritage_intel",
                    title="Geni.com: @" + handle + " → " + gn_name,
                    url="https://www.geni.com/people/" + handle,
                    snippet="Geni.com: handle=" + handle + " name=" + gn_name + " [family tree + relatives]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "geni",
                          "value": handle, "real_name": gn_name},
                ))
    except Exception:
        pass

    # 3. BillionGraves (real name!)
    try:
        bg_resp = await client.get(
            "https://billiongraves.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bg_resp.status_code == 200:
            html3 = bg_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            bg_name = re.sub(r'\s*[-–]\s*BillionGraves.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if bg_name and bg_name.lower() != handle.lower() and "billion" not in bg_name.lower():
                findings.append(Finding(
                    kind="identity", source="genealogy_heritage_intel",
                    title="BillionGraves: @" + handle + " → " + bg_name,
                    url="https://billiongraves.com/user/" + handle,
                    snippet="BillionGraves: handle=" + handle + " name=" + bg_name + " [cemetery records]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "billiongraves",
                          "value": handle, "real_name": bg_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="genealogy_heritage_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
