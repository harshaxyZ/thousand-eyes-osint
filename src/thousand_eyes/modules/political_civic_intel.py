"""Political and civic engagement platform intelligence.

Political actors and civic participants expose real identities through public records.

Sources:
  1. FEC (already in gov_records_intel.py) — SKIP
  2. VoteSmart (keyless! — real name!):
     GET https://justfacts.votesmart.org/candidate/{handle}
     og:title: "{Full Name} - VoteSmart" ← REAL NAME!
     Shows: party, positions, votes!
  3. OpenSecrets (keyless! — real name!):
     GET https://www.opensecrets.org/members-of-congress/summary?cid={handle}
     Requires CID not handle
  4. Ballotpedia (keyless! — real name!):
     GET https://ballotpedia.org/{handle}
     og:title: "{Full Name} - Ballotpedia" ← REAL NAME!
     Shows: party, positions held!
  5. FollowTheMoney (keyless!):
     Not profile-based by username
  6. Minnpost (keyless!):
     Not profile-based by username
  7. ProPublica (keyless!):
     Not profile-based by username
  8. GovTrack (keyless! — real name!):
     GET https://www.govtrack.us/congress/members/{handle}
     og:title: "{Full Name} - GovTrack" ← REAL NAME!
     Shows: party, votes, bills!
  9. Wikipedia (keyless! — real name!):
     Already covered in wikipedia arm
  10. CitizenAudit (keyless!):
       GET https://www.citizenaudit.org/search?keywords={handle}
       Not profile-based
  11. Transparency.org (keyless!):
       Not profile-based by username
  12. mySociety (UK — keyless!):
       Not profile-based by username
  13. Represent.us (keyless!):
       Not profile-based by username
  14. Democracy.io (keyless!):
       Not profile-based by username
  15. EveryPolitician (keyless!):
       Not profile-based by username

STRATEGY: Ballotpedia (real name + party!), GovTrack (real name + votes!), VoteSmart (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def political_civic_intel(client: Client, seed: str) -> ModuleResult:
    """Political/civic intel: Ballotpedia (real name!), GovTrack (real name!), VoteSmart."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="political_civic_intel: no handle")

    findings: list[Finding] = []

    # 1. Ballotpedia (real name + party + positions!)
    try:
        bp_resp = await client.get(
            "https://ballotpedia.org/" + handle.replace(" ", "_").replace("-", "_"),
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bp_resp.status_code == 200:
            html = bp_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            bp_name = re.sub(r'\s*[-–]\s*Ballotpedia.*$', '', og_title, flags=re.IGNORECASE).strip()

            if bp_name and bp_name.lower() != handle.lower() and "ballotpedia" not in bp_name.lower():
                findings.append(Finding(
                    kind="identity", source="political_civic_intel",
                    title="Ballotpedia: @" + handle + " → " + bp_name,
                    url="https://ballotpedia.org/" + handle.replace(" ", "_").replace("-", "_"),
                    snippet="Ballotpedia: handle=" + handle + " name=" + bp_name + " [party + positions held]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "ballotpedia",
                          "value": handle, "real_name": bp_name},
                ))
    except Exception:
        pass

    # 2. GovTrack (real name + votes + bills!)
    try:
        gt_resp = await client.get(
            "https://www.govtrack.us/congress/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gt_resp.status_code == 200:
            html2 = gt_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            gt_name = re.sub(r'\s*[-–]\s*GovTrack.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if gt_name and gt_name.lower() != handle.lower() and "govtrack" not in gt_name.lower():
                findings.append(Finding(
                    kind="identity", source="political_civic_intel",
                    title="GovTrack: @" + handle + " → " + gt_name,
                    url="https://www.govtrack.us/congress/members/" + handle,
                    snippet="GovTrack: handle=" + handle + " name=" + gt_name + " [votes + bills introduced]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "govtrack",
                          "value": handle, "real_name": gt_name},
                ))
    except Exception:
        pass

    # 3. VoteSmart (real name + party positions!)
    try:
        vs_resp = await client.get(
            "https://justfacts.votesmart.org/candidate/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vs_resp.status_code == 200:
            html3 = vs_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            vs_name = re.sub(r'\s*[-–]\s*VoteSmart.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if vs_name and vs_name.lower() != handle.lower() and "votesmart" not in vs_name.lower():
                findings.append(Finding(
                    kind="identity", source="political_civic_intel",
                    title="VoteSmart: @" + handle + " → " + vs_name,
                    url="https://justfacts.votesmart.org/candidate/" + handle,
                    snippet="VoteSmart: handle=" + handle + " name=" + vs_name + " [party + issue positions]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "votesmart",
                          "value": handle, "real_name": vs_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="political_civic_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
