"""Financial platform intelligence — investing, crowdfunding, fintech profiles.

Investors and entrepreneurs often reveal professional info on financial platforms.

Sources:
  1. AngelList / Wellfound (keyless!):
     GET https://wellfound.com/u/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     og:description: role + company (e.g., "Investor at Sequoia Capital")

  2. Crunchbase (keyless!):
     GET https://www.crunchbase.com/person/{handle}
     og:title: "{Full Name} - Crunchbase" ← REAL NAME!
     og:description: role + company
     (Investor/founder profiles are public)

  3. LinkedIn (keyless! — but they block):
     Already covered in linkedin_deep2.py

  4. IndieHackers (keyless! — already in social_sharing_intel.py):
     Already covered

  5. Kickstarter (keyless!):
     GET https://www.kickstarter.com/profile/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     Shows backed/created projects

  6. Indiegogo (keyless!):
     GET https://www.indiegogo.com/individuals/{handle}

  7. Republic.co / Republic Crypto (requires account) — SKIP

  8. Robinhood (requires account) — SKIP

  9. YCombinator (keyless!):
     GET https://www.ycombinator.com/people/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     Shows YC batch + company + role

  10. HackerNews (Y Combinator) profile:
       Already covered via multiple arms

  11. Carta (startup equity — requires account) — SKIP

  12. Fundrise (keyless!):
       Not useful for identity pivot

STRATEGY: Wellfound/AngelList (role + company!), Crunchbase (name + company!), Kickstarter (name!), YC (batch + company!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def financial_intel(client: Client, seed: str) -> ModuleResult:
    """Financial intel: Wellfound (role + company!), Crunchbase (name!), Kickstarter (name!), YC."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="financial_intel: no handle")

    findings: list[Finding] = []

    # 1. Wellfound / AngelList (keyless! — real name + role + company!)
    try:
        wf_resp = await client.get(
            "https://wellfound.com/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wf_resp.status_code == 200:
            html = wf_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            if og_title and "wellfound" not in og_title.lower() and og_title.lower() != handle.lower():
                findings.append(Finding(
                    kind="identity", source="financial_intel",
                    title="Wellfound: @" + handle + " → " + og_title,
                    url="https://wellfound.com/u/" + handle,
                    snippet="Wellfound: handle=" + handle
                            + " name=" + og_title
                            + (" role=" + og_desc[:50] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "wellfound",
                          "value": handle,
                          "real_name": og_title,
                          "role": og_desc[:60]},
                ))
    except Exception:
        pass

    # 2. Kickstarter profile (keyless! — real name!)
    try:
        ks_resp = await client.get(
            "https://www.kickstarter.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ks_resp.status_code == 200:
            html2 = ks_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            # Strip " - Kickstarter"
            ks_name = re.sub(r'\s*[-–]\s*Kickstarter.*$', '', og_title2).strip()

            if ks_name and ks_name.lower() != handle.lower() and "kickstarter" not in ks_name.lower():
                findings.append(Finding(
                    kind="identity", source="financial_intel",
                    title="Kickstarter: @" + handle + " → " + ks_name,
                    url="https://www.kickstarter.com/profile/" + handle,
                    snippet="Kickstarter: handle=" + handle + " name=" + ks_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "kickstarter",
                          "value": handle,
                          "real_name": ks_name},
                ))
    except Exception:
        pass

    # 3. YCombinator people page (keyless! — real name + company + batch!)
    try:
        yc_resp = await client.get(
            "https://www.ycombinator.com/people/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if yc_resp.status_code == 200:
            html3 = yc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            og_desc3 = og_desc_m3.group(1).strip() if og_desc_m3 else ""

            if og_title3 and "ycombinator" not in og_title3.lower():
                findings.append(Finding(
                    kind="identity", source="financial_intel",
                    title="YCombinator: @" + handle + " → " + og_title3,
                    url="https://www.ycombinator.com/people/" + handle,
                    snippet="YC: handle=" + handle
                            + " name=" + og_title3
                            + (" role=" + og_desc3[:50] if og_desc3 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "ycombinator",
                          "value": handle,
                          "real_name": og_title3},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="financial_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
