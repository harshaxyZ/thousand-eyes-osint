"""Professional network intelligence — beyond LinkedIn, targeting professional directories.

Professional directories often have full name, employer, job title, and sometimes contact.

Sources:
  1. Crunchbase (keyless!):
     GET https://www.crunchbase.com/person/{handle}
     og:title: "{Full Name} - {Job Title} | Crunchbase"
     og:description: "{company}, {bio snippet}"

  2. AngelList/Wellfound (keyless!):
     GET https://wellfound.com/{handle}
     og: profile

  3. Xing (German LinkedIn — 15M users):
     GET https://www.xing.com/profile/{handle}
     og:title: "{Full Name} | XING"

  4. Viadeo (French LinkedIn):
     GET https://www.viadeo.com/p/{handle}

  5. MuckRack (journalist profiles):
     GET https://muckrack.com/{handle}
     og:title: "{Full Name} - {Title} | Muck Rack"
     og:description: "{bio}"
     EXTREMELY rich — journalists' full profile!

  6. Clutch.co (B2B reviews — company profiles):
     Not useful for person pivot

  7. G2 (B2B software reviews):
     GET https://www.g2.com/users/{handle}

  8. Contra (freelance — keyless!):
     GET https://contra.com/{handle}
     og:title: "{Full Name} | Contra"

  9. Toptal (freelance):
     GET https://www.toptal.com/resume/{handle}

  10. Fiverr (freelance):
      GET https://www.fiverr.com/{handle}
      og:title: "{handle}'s Profile | Fiverr"
      og:description: "Seller Level, Country, Languages"

  11. Upwork (freelance):
      GET https://www.upwork.com/freelancers/{handle}
      og:title: "{Full Name} - {Title} | Upwork"

  12. ClearBit (requires API key) — SKIP

STRATEGY: MuckRack (journalist real name + title!), Crunchbase (startup founder!), Fiverr (location + level!), Upwork (name + title!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def professional_intel(client: Client, seed: str) -> ModuleResult:
    """Professional intel: MuckRack (journalist name + title!), Crunchbase, Fiverr, Upwork (name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="professional_intel: no handle")

    findings: list[Finding] = []

    # 1. MuckRack (journalist profiles — full name + title + bio!)
    try:
        mr_resp = await client.get(
            "https://muckrack.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mr_resp.status_code == 200:
            html = mr_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "Muck Rack" in og_title:
                # Format: "{Full Name} - {Title} | Muck Rack"
                mr_parts = og_title.replace("| Muck Rack", "").strip()
                parts = mr_parts.split(" - ", 1)
                mr_name = parts[0].strip()
                mr_title = parts[1].strip() if len(parts) > 1 else ""

                if mr_name and mr_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="professional_intel",
                        title="MuckRack: " + mr_name
                              + (" — " + mr_title if mr_title else ""),
                        url="https://muckrack.com/" + handle,
                        snippet="MuckRack: name=" + mr_name
                                + (" title=" + mr_title if mr_title else "")
                                + (" bio=" + og_desc[:40] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "muckrack",
                              "value": handle,
                              "real_name": mr_name,
                              "job_title": mr_title},
                    ))
    except Exception:
        pass

    # 2. Crunchbase person profile (startup founder/investor)
    try:
        cb_resp = await client.get(
            "https://www.crunchbase.com/person/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cb_resp.status_code == 200:
            html2 = cb_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""
            og_desc2 = desc_m2.group(1).strip() if desc_m2 else ""

            if og_title2 and "Crunchbase" in og_title2:
                cb_parts = og_title2.replace("| Crunchbase", "").strip()
                parts2 = cb_parts.split(" - ", 1)
                cb_name = parts2[0].strip()
                cb_title = parts2[1].strip() if len(parts2) > 1 else ""

                if cb_name and len(cb_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="professional_intel",
                        title="Crunchbase: " + cb_name
                              + (" — " + cb_title if cb_title else ""),
                        url="https://www.crunchbase.com/person/" + handle,
                        snippet="Crunchbase: name=" + cb_name
                                + (" title=" + cb_title if cb_title else "")
                                + (" bio=" + og_desc2[:40] if og_desc2 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "crunchbase",
                              "value": handle,
                              "real_name": cb_name},
                    ))
    except Exception:
        pass

    # 3. Fiverr profile (freelance — location + level + languages!)
    try:
        fiverr_resp = await client.get(
            "https://www.fiverr.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fiverr_resp.status_code == 200:
            html3 = fiverr_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""
            og_desc3 = desc_m3.group(1).strip() if desc_m3 else ""

            if og_title3 and "Fiverr" in og_title3:
                # Format: "{handle}'s Profile | Fiverr"
                fiverr_name = og_title3.replace("'s Profile", "").replace("| Fiverr", "").strip()
                if fiverr_name:
                    findings.append(Finding(
                        kind="signal", source="professional_intel",
                        title="Fiverr: @" + handle
                              + (" — " + og_desc3[:40] if og_desc3 else ""),
                        url="https://www.fiverr.com/" + handle,
                        snippet="Fiverr: handle=" + handle
                                + (" desc=" + og_desc3[:60] if og_desc3 else ""),
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "fiverr", "value": handle},
                    ))
    except Exception:
        pass

    # 4. Upwork (og: name + title!)
    try:
        uw_resp = await client.get(
            "https://www.upwork.com/freelancers/~" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if uw_resp.status_code == 200:
            html4 = uw_resp.text
            title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            desc_m4 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = title_m4.group(1).strip() if title_m4 else ""
            og_desc4 = desc_m4.group(1).strip() if desc_m4 else ""

            if og_title4 and "Upwork" in og_title4:
                uw_parts = og_title4.replace("| Upwork", "").strip()
                parts4 = uw_parts.split(" - ", 1)
                uw_name = parts4[0].strip()
                uw_title = parts4[1].strip() if len(parts4) > 1 else ""

                if uw_name and len(uw_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="professional_intel",
                        title="Upwork: " + uw_name
                              + (" — " + uw_title if uw_title else ""),
                        url="https://www.upwork.com/freelancers/~" + handle,
                        snippet="Upwork: name=" + uw_name
                                + (" title=" + uw_title if uw_title else "")
                                + (" bio=" + og_desc4[:40] if og_desc4 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "upwork",
                              "value": handle,
                              "real_name": uw_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="professional_intel: no professional data for @" + handle)
    return ModuleResult(findings=findings)
