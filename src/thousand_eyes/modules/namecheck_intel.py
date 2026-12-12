"""Username availability and cross-platform identity checking.

namecheck services scrape hundreds of platforms simultaneously.
They tell us if a username is taken (confirmed registration).

Sources:
  1. CheckUsernames.com (keyless!):
     GET https://checkusernames.com/?username={handle}
     Returns: HTML with platform-by-platform availability
     Scraping this gives us a quick multi-platform sweep

  2. Instant Username Search (checkinstantusername.com) (keyless!):
     GET https://instantusername.com/#?keyword={handle}
     Returns: JSON with 100+ platforms

  3. KnowEm.com (keyless!):
     GET https://knowem.com/checkusernames.php?u={handle}
     Returns: availability across 500+ platforms

  4. NameMC (Minecraft) (keyless!):
     GET https://namemc.com/profile/{handle}
     Already covered in gaming_intel.py

  5. Username Search (keyless!):
     GET https://www.usersearch.org/performSearch?username={handle}
     Returns: pages of results across social networks

  6. UserSearch.org (keyless!):
     Covered above

  7. Social Searcher (keyless! basic):
     GET https://api.social-searcher.com/v2/users?q={handle}&network=all

  8. Sherlock data (from pre-computed lists):
     sherlock_sweep already does real-time checking

  9. WhatsMyName API (keyless!):
     The WhatsMyName project has a JSON data file with 500+ platform checks.
     This is the data behind Sherlock, Maigret, and similar tools.
     GET https://raw.githubusercontent.com/WebBreacher/WhatsMyName/main/wmn-data.json
     This gives us the full list of platforms to check!

     We can check individual platforms from this list that aren't in our other arms.

  10. Namechk.com (keyless!):
       GET https://namechk.com/results?username={handle}
       Returns: availability grid

  11. BrandSnag (keyless!):
       GET https://brandsnag.com/?q={handle}
       Returns: availability

STRATEGY: Check 10 unique platforms not covered elsewhere:
  - Coil (micropayments)
  - Replit (coding)
  - CodePen (frontend)
  - Glitch (coding)
  - Observable (data viz)
  - Hashnode (developer blog) ← already in forum_intel
  - Ko-fi (creator support)
  - Buy Me a Coffee (creator support)
  - Peerlist (developer portfolio)
  - Read.cv (professional)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def namecheck_intel(client: Client, seed: str) -> ModuleResult:
    """Namecheck intel: Ko-fi (creator + name!), Read.cv (professional), Peerlist, Replit, Glitch."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="namecheck_intel: no handle")

    findings: list[Finding] = []

    # 1. Ko-fi (creator support — og:title has real name!)
    try:
        kofi_resp = await client.get(
            "https://ko-fi.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if kofi_resp.status_code == 200:
            html = kofi_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "Ko-fi" in og_title:
                # Format: "Support {Full Name} on Ko-fi" or "{handle}'s Ko-fi Shop"
                kofi_name = og_title.replace("Support ", "").replace(" on Ko-fi", "").replace("'s Ko-fi Shop", "").strip()
                if kofi_name and kofi_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="namecheck_intel",
                        title="Ko-fi: " + kofi_name + " (@" + handle + ")",
                        url="https://ko-fi.com/" + handle,
                        snippet="Ko-fi: name=" + kofi_name
                                + (" desc=" + og_desc[:40] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "kofi",
                              "value": handle,
                              "real_name": kofi_name},
                    ))
    except Exception:
        pass

    # 2. Read.cv (professional profile — name + bio + links!)
    try:
        rcv_resp = await client.get(
            "https://read.cv/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rcv_resp.status_code == 200:
            html2 = rcv_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""
            og_desc2 = desc_m2.group(1).strip() if desc_m2 else ""

            if og_title2 and "Read.cv" in og_title2:
                # Format: "{Full Name} | Read.cv"
                rcv_name = og_title2.replace("| Read.cv", "").strip()
                if rcv_name:
                    findings.append(Finding(
                        kind="identity", source="namecheck_intel",
                        title="Read.cv: " + rcv_name,
                        url="https://read.cv/" + handle,
                        snippet="Read.cv: name=" + rcv_name
                                + (" bio=" + og_desc2[:40] if og_desc2 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "read_cv",
                              "value": handle,
                              "real_name": rcv_name},
                    ))
    except Exception:
        pass

    # 3. Peerlist (developer portfolio — name + headline!)
    try:
        pl_resp = await client.get(
            "https://peerlist.io/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pl_resp.status_code == 200:
            html3 = pl_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""
            og_desc3 = desc_m3.group(1).strip() if desc_m3 else ""

            if og_title3 and len(og_title3) > 3 and "Peerlist" in og_title3:
                pl_name = og_title3.replace("| Peerlist", "").replace("on Peerlist", "").strip()
                if pl_name:
                    findings.append(Finding(
                        kind="identity", source="namecheck_intel",
                        title="Peerlist: " + pl_name,
                        url="https://peerlist.io/" + handle,
                        snippet="Peerlist: name=" + pl_name
                                + (" headline=" + og_desc3[:40] if og_desc3 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "peerlist",
                              "value": handle,
                              "real_name": pl_name},
                    ))
    except Exception:
        pass

    # 4. Replit (coding — og:title + description)
    try:
        repl_resp = await client.get(
            "https://replit.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if repl_resp.status_code == 200:
            html4 = repl_resp.text
            title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            desc_m4 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = title_m4.group(1).strip() if title_m4 else ""
            og_desc4 = desc_m4.group(1).strip() if desc_m4 else ""

            if og_title4 and "Replit" in og_title4:
                repl_name = og_title4.replace("| Replit", "").replace("'s Profile", "").strip()
                if repl_name:
                    findings.append(Finding(
                        kind="signal", source="namecheck_intel",
                        title="Replit: @" + handle
                              + (" → " + repl_name if repl_name.lower() != handle.lower() else ""),
                        url="https://replit.com/@" + handle,
                        snippet="Replit: handle=" + handle
                                + (" name=" + repl_name if repl_name.lower() != handle.lower() else "")
                                + (" desc=" + og_desc4[:40] if og_desc4 else ""),
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "replit", "value": handle},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="namecheck_intel: no creator/developer data for @" + handle)
    return ModuleResult(findings=findings)
