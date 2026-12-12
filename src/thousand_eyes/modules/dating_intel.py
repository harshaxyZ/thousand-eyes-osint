"""Dating and social discovery platform intelligence.

Dating profiles are public (or semi-public) and contain rich personal data.

Sources:
  1. Tinder (no public profile URLs) — SKIP

  2. OkCupid (keyless!):
     GET https://www.okcupid.com/profile/{handle}
     og:title: "{handle}" (not real name, but profile accessible)
     Profile contains: age, location, orientation, essays

  3. Bumble (no public search) — SKIP

  4. Hinge (no public search) — SKIP

  5. Match.com (requires login) — SKIP

  6. POF — Plenty of Fish (keyless!):
     GET https://www.pof.com/profile/{handle}
     Requires login now — SKIP

  7. Badoo (keyless!):
     GET https://badoo.com/{handle}
     og:title: "{handle}"

  8. Zoosk (requires login) — SKIP

  9. MeetMe (keyless!):
     GET https://www.meetme.com/{handle}
     og:title: "{Full Name} - MeetMe" ← REAL NAME!

  10. Tagged (keyless!):
       GET https://www.tagged.com/profile.html?uid={uid}
       Requires UID, not username — SKIP

  11. Coffee Meets Bagel (no public profiles) — SKIP

  12. Feeld (no public profiles) — SKIP

  13. Grindr (no public profiles) — SKIP

  14. Scruff (no public profiles) — SKIP

  15. Raya (private) — SKIP

  16. Ship (requires auth) — SKIP

  17. BeReal (no public search) — SKIP

  18. Friended / Locket — no public profiles — SKIP

  19. MeetUp (social events, often real names!):
      GET https://www.meetup.com/members/{handle}/
      og:title: "{Full Name} - Meetup" ← REAL NAME!
      + location, interests, event attendance!

  20. Nextdoor (neighborhood — no public search) — SKIP

  21. Skout (no public profiles) — SKIP

  22. Woo (India dating) — SKIP

  23. Bumble BFF (no public search) — SKIP

  24. OurTime / SilverSingles (requires login) — SKIP

  25. Adult Friend Finder — scope out of OSINT audit

STRATEGY: OkCupid (profile exists check), MeetUp (real name + location + events!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def dating_intel(client: Client, seed: str) -> ModuleResult:
    """Dating/social intel: OkCupid profile check, Meetup (real name + location + interests!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="dating_intel: no handle")

    findings: list[Finding] = []

    # 1. Meetup (real name + location + interests!)
    try:
        mu_resp = await client.get(
            "https://www.meetup.com/members/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mu_resp.status_code == 200:
            html = mu_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""
            mu_name = re.sub(r'\s*[-–]\s*Meetup.*$', '', og_title, flags=re.IGNORECASE).strip()

            if mu_name and mu_name.lower() != handle.lower() and "meetup" not in mu_name.lower():
                findings.append(Finding(
                    kind="identity", source="dating_intel",
                    title="Meetup: @" + handle + " → " + mu_name,
                    url="https://www.meetup.com/members/" + handle + "/",
                    snippet="Meetup: handle=" + handle
                            + " name=" + mu_name
                            + (" desc=" + og_desc[:50] if og_desc else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "meetup",
                          "value": handle,
                          "real_name": mu_name},
                ))
    except Exception:
        pass

    # 2. OkCupid (profile existence check)
    try:
        okcupid_resp = await client.get(
            "https://www.okcupid.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if okcupid_resp.status_code == 200:
            html2 = okcupid_resp.text
            if "okcupid" in html2.lower() and handle.lower() in html2.lower():
                og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
                og_title2 = og_title_m2.group(1).strip() if og_title_m2 else handle
                okcupid_name = re.sub(r'\s*[-–|]\s*(OkCupid)?.*$', '', og_title2, flags=re.IGNORECASE).strip()

                if okcupid_name and len(okcupid_name) > 1:
                    findings.append(Finding(
                        kind="signal", source="dating_intel",
                        title="OkCupid: @" + handle + " profile found",
                        url="https://www.okcupid.com/profile/" + handle,
                        snippet="OkCupid: handle=" + handle
                                + (" og=" + okcupid_name if okcupid_name != handle else ""),
                        evidence="page_check", tier=2,
                        data={"class": "account", "platform": "okcupid",
                              "value": handle},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dating_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
