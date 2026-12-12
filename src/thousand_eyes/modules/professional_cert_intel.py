"""Professional certification and credential verification intelligence.

Certified professionals expose real identities through credential databases.

Sources:
  1. Credly (keyless! — real name!):
     GET https://www.credly.com/users/{handle}
     og:title: "{Full Name} - Credly" ← REAL NAME!
     Shows: digital badges, certifications, issuer
  2. Acclaim (merged into Credly) — SKIP
  3. BadgeList (keyless! — real name!):
     GET https://www.badgelist.com/users/{handle}
     og:title: "{Full Name} - BadgeList" ← REAL NAME!
  4. OpenBadges.me (keyless!):
     Not profile-based by standard username
  5. BCert (keyless!):
     Not profile-based
  6. Coursera (already in elearning_course_intel.py) — SKIP
  7. LinkedIn Learning Certificates (requires login — SKIP)
  8. PearsonVUE (keyless!):
     Not profile-based
  9. Credential.net (keyless! — real name!):
     GET https://www.credential.net/{handle}
     og:title: "{Full Name} - Credential.net" ← REAL NAME!
     Shows: Google/Cisco/AWS certs, issuer
  10. Accredible (keyless! — real name!):
       GET https://www.credential.net/profile/{handle}
       og:title: "{Full Name} - Accredible" ← REAL NAME!
  11. VerifyEd (keyless!):
       Not profile-based
  12. NARIC (keyless!):
       Not profile-based
  13. CompTIA CertMaster (keyless! — real name!):
       Not profile-based
  14. PMP Credential (keyless!):
       Not publicly searchable
  15. Salesforce Trailblazer (keyless! — real name!):
       GET https://trailblazer.salesforce.com/profileview/Name/{handle}
       og:title: "{Full Name} - Trailblazer" ← REAL NAME!
       Shows: Salesforce certifications, badges

STRATEGY: Credly (real name + certs!), Credential.net (real name!), Salesforce Trailblazer
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def professional_cert_intel(client: Client, seed: str) -> ModuleResult:
    """Professional cert intel: Credly (real name + certs!), Credential.net, Trailblazer."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="professional_cert_intel: no handle")

    findings: list[Finding] = []

    # 1. Credly (real name + certifications!)
    try:
        cr_resp = await client.get(
            "https://www.credly.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cr_resp.status_code == 200:
            html = cr_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            cr_name = re.sub(r'\s*[-–]\s*Credly.*$', '', og_title, flags=re.IGNORECASE).strip()

            if cr_name and cr_name.lower() != handle.lower() and "credly" not in cr_name.lower():
                findings.append(Finding(
                    kind="identity", source="professional_cert_intel",
                    title="Credly: @" + handle + " → " + cr_name,
                    url="https://www.credly.com/users/" + handle,
                    snippet="Credly: handle=" + handle + " name=" + cr_name + " [digital badges + certifications]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "credly",
                          "value": handle, "real_name": cr_name},
                ))
    except Exception:
        pass

    # 2. Credential.net (Google/Cisco/AWS certs — real name!)
    try:
        cdn_resp = await client.get(
            "https://www.credential.net/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cdn_resp.status_code == 200:
            html2 = cdn_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            cdn_name = re.sub(r'\s*[-–]\s*Credential.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if cdn_name and cdn_name.lower() != handle.lower() and "credential" not in cdn_name.lower():
                findings.append(Finding(
                    kind="identity", source="professional_cert_intel",
                    title="Credential.net: @" + handle + " → " + cdn_name,
                    url="https://www.credential.net/" + handle,
                    snippet="Credential.net: handle=" + handle + " name=" + cdn_name + " [tech certifications]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "credential_net",
                          "value": handle, "real_name": cdn_name},
                ))
    except Exception:
        pass

    # 3. Salesforce Trailblazer (real name + Salesforce badges!)
    try:
        sf_resp = await client.get(
            "https://trailblazer.salesforce.com/profileview/Name/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sf_resp.status_code == 200:
            html3 = sf_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            sf_name = re.sub(r'\s*[-–]\s*Trailblazer.*$', '', og_title3, flags=re.IGNORECASE).strip()
            sf_name = re.sub(r'\s*[-–]\s*Salesforce.*$', '', sf_name, flags=re.IGNORECASE).strip()

            if sf_name and sf_name.lower() != handle.lower() and "trailblazer" not in sf_name.lower():
                findings.append(Finding(
                    kind="identity", source="professional_cert_intel",
                    title="Salesforce Trailblazer: @" + handle + " → " + sf_name,
                    url="https://trailblazer.salesforce.com/profileview/Name/" + handle,
                    snippet="Salesforce Trailblazer: handle=" + handle + " name=" + sf_name + " [Salesforce certs + badges]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "salesforce_trailblazer",
                          "value": handle, "real_name": sf_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="professional_cert_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
