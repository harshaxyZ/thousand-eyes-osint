"""Political and civic engagement intelligence.

Political activity is public record in many countries. FEC data,
voter registration, election results — all public.

Sources:
  1. FEC (campaign finance — keyless! — already in gov_records_intel.py) — SKIP

  2. ProPublica Congress API (keyless!):
     GET https://api.propublica.org/congress/v1/members/{member_id}.json
     Requires ProPublica API key — SKIP

  3. OpenSecrets (keyless!):
     GET https://www.opensecrets.org/campaign-expenditures/vendor?vendor={name}&cycle=2024
     Returns: who is paying this vendor + which campaigns

  4. FollowTheMoney (keyless!):
     GET https://www.followthemoney.org/entity-search?search={name}
     State-level campaign finance

  5. VoteSmart (keyless!):
     GET https://votesmart.org/search/#search={name}&type=candidate
     Returns: candidate voting records + positions

  6. Ballotpedia (keyless!):
     GET https://ballotpedia.org/Special:Search?search={name}
     Wikipedia for elections — real names + positions + history

  7. Twitter Lists (political — complex) — SKIP

  8. Politico (keyless!):
     GET https://www.politico.com/staff/{handle}
     og:title: "{Full Name} - POLITICO" ← REAL NAME!
     Journalist/staffer profiles

  9. Roll Call (US Congress reporting — keyless!):
     GET https://rollcall.com/staff/{handle}

  10. The Hill (keyless!):
       GET https://thehill.com/author/{handle}/
       og:title: "{Full Name} - The Hill" ← REAL NAME!

  11. OpenParliament (Canadian Parliament — keyless!):
       GET https://openparliament.ca/politicians/{handle}/
       og:title: "{Full Name} | openparliament.ca" ← REAL NAME!
       Also: riding, party, votes!

  12. EveryPolitician (global legislators):
       GitHub-based JSON — 1000+ parliaments

  13. Data.Parliament.uk (UK — keyless!):
       GET https://www.parliament.uk/biographies/lords/{handle}/{id}
       UK House of Lords/Commons members

  14. Change.org profile (petitions — keyless!):
       GET https://www.change.org/p/{handle}
       Creator name in og:description

STRATEGY: Ballotpedia (real name + political history!), The Hill (journalist real name!),
          OpenParliament CA (politician real name + riding!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def political_intel(client: Client, seed: str) -> ModuleResult:
    """Political intel: Ballotpedia (politician real name!), The Hill (journalist!), OpenParliament."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="political_intel: no handle")

    findings: list[Finding] = []

    # 1. Ballotpedia (elections encyclopedia — real name!)
    try:
        bp_resp = await client.get(
            "https://ballotpedia.org/" + handle.replace(" ", "_"),
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bp_resp.status_code == 200:
            html = bp_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            if og_title and "ballotpedia" not in og_title.lower():
                findings.append(Finding(
                    kind="identity", source="political_intel",
                    title="Ballotpedia: " + og_title + " [politician]",
                    url="https://ballotpedia.org/" + handle.replace(" ", "_"),
                    snippet="Ballotpedia: handle=" + handle
                            + " title=" + og_title
                            + (" desc=" + og_desc[:50] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "ballotpedia",
                          "value": handle,
                          "real_name": og_title,
                          "profession": "politician"},
                ))
    except Exception:
        pass

    # 2. The Hill (news/political — real name!)
    try:
        th_resp = await client.get(
            "https://thehill.com/author/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if th_resp.status_code == 200:
            html2 = th_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            th_name = re.sub(r'\s*[-–]\s*The Hill.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if th_name and th_name.lower() != handle.lower() and "hill" not in th_name.lower():
                findings.append(Finding(
                    kind="identity", source="political_intel",
                    title="The Hill: " + th_name + " [political journalist]",
                    url="https://thehill.com/author/" + handle + "/",
                    snippet="The Hill: handle=" + handle + " name=" + th_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "thehill",
                          "value": handle,
                          "real_name": th_name,
                          "profession": "journalist"},
                ))
    except Exception:
        pass

    # 3. Politico staff (real name!)
    try:
        pc_resp = await client.get(
            "https://www.politico.com/staff/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if pc_resp.status_code == 200:
            html3 = pc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            pc_name = re.sub(r'\s*[-–]\s*POLITICO.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if pc_name and pc_name.lower() != handle.lower() and "politico" not in pc_name.lower():
                findings.append(Finding(
                    kind="identity", source="political_intel",
                    title="Politico: " + pc_name + " [political journalist]",
                    url="https://www.politico.com/staff/" + handle,
                    snippet="Politico: handle=" + handle + " name=" + pc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "politico",
                          "value": handle,
                          "real_name": pc_name,
                          "profession": "journalist"},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="political_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
