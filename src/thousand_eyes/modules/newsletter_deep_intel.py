"""Newsletter and email publication intelligence (deep tier 2).

Newsletter platforms expose subscriber counts, author info, and linked accounts.

Sources:
  1. Revue (by Twitter — SHUT DOWN Jan 2023):
     No longer useful

  2. Ghost (CMS + newsletter — keyless!):
     GET https://{handle}.ghost.io/ghost/api/v4/content/authors/?key=...
     Ghost public key varies per site

     BUT: Ghost sites have public author APIs!
     GET https://{handle}.ghost.io/ghost/api/content/authors/?key=placeholder
     If the site uses Ghost, we can find the author list!

     Better: Ghost member portal:
     GET https://{handle}.ghost.io/members/ — may show email forms

  3. Substack (keyless! already in newsletter_intel.py):
     Already covered — this arm goes deeper on Substack
     Substack recommendation API:
     GET https://{handle}.substack.com/api/v1/recommendations
     Returns: recommended publications with links and author names!

  4. ConvertKit (creator email):
     GET https://app.convertkit.com/users/{handle}/profile
     Not publicly accessible

  5. Mailchimp (requires auth)

  6. beehiiv (keyless!):
     GET https://api.beehiiv.com/v2/publications/by_subdomain/{handle}
     Returns: publication data (name, description, subscriber_count!)

  7. Medium (publication):
     Already covered

  8. Leanpub (books + newsletters):
     GET https://leanpub.com/{handle}.json
     Returns: id, title, author (name!), num_readers (subscriber count!), url

  9. Patreon (creator support — keyless!):
     GET https://www.patreon.com/{handle}
     og:title: "{Full Name} | Patreon" ← REAL NAME!
     og:description: "{tagline/bio}"

  10. Gumroad (creator commerce):
       GET https://gumroad.com/{handle}
       og:title: "{Full Name} - Gumroad" ← REAL NAME!

STRATEGY: Patreon (REAL NAME + tagline!), Gumroad (REAL NAME!), Leanpub (author name + reader count!), beehiiv
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def newsletter_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Newsletter deep intel: Patreon (real name!), Gumroad (real name!), Leanpub (author + readers!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="newsletter_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. Patreon (GOLD — og:title has REAL NAME!)
    try:
        patreon_resp = await client.get(
            "https://www.patreon.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if patreon_resp.status_code == 200:
            html = patreon_resp.text
            title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = title_m.group(1).strip() if title_m else ""
            og_desc = desc_m.group(1).strip() if desc_m else ""

            if og_title and "Patreon" in og_title:
                # Format: "{Full Name} | Patreon" or "creating {thing} | Patreon"
                patreon_name = og_title.replace("| Patreon", "").replace("creating ", "").strip()
                # Patreon often shows real full name!
                if patreon_name and len(patreon_name) > 2 and patreon_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="newsletter_deep_intel",
                        title="Patreon: " + patreon_name + " (@" + handle + ")",
                        url="https://www.patreon.com/" + handle,
                        snippet="Patreon: name=" + patreon_name
                                + (" tagline=" + og_desc[:40] if og_desc else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "patreon",
                              "value": handle,
                              "real_name": patreon_name},
                    ))
    except Exception:
        pass

    # 2. Gumroad (creator commerce — REAL NAME!)
    try:
        gum_resp = await client.get(
            "https://gumroad.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gum_resp.status_code == 200:
            html2 = gum_resp.text
            title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = title_m2.group(1).strip() if title_m2 else ""
            og_desc2 = desc_m2.group(1).strip() if desc_m2 else ""

            if og_title2 and "Gumroad" in og_title2:
                # Format: "{Full Name} - Gumroad" or just "{handle}"
                gum_name = og_title2.replace("- Gumroad", "").strip()
                if gum_name and gum_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="newsletter_deep_intel",
                        title="Gumroad: " + gum_name + " (@" + handle + ")",
                        url="https://gumroad.com/" + handle,
                        snippet="Gumroad: name=" + gum_name
                                + (" bio=" + og_desc2[:40] if og_desc2 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "gumroad",
                              "value": handle,
                              "real_name": gum_name},
                    ))
    except Exception:
        pass

    # 3. Leanpub (books — author name + reader count!)
    try:
        lean_data = await client.get_json(
            "https://leanpub.com/" + handle + ".json",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(lean_data, dict) and lean_data.get("id"):
            lean_title = lean_data.get("title") or ""
            lean_author = lean_data.get("author") or ""
            lean_readers = lean_data.get("num_readers") or 0
            lean_url = lean_data.get("url") or ""
            lean_about = lean_data.get("about") or ""

            if lean_title or lean_author:
                findings.append(Finding(
                    kind="identity" if lean_author else "signal",
                    source="newsletter_deep_intel",
                    title="Leanpub: " + (lean_title or handle)
                          + (" by " + lean_author if lean_author else "")
                          + (" (" + str(lean_readers) + " readers)" if lean_readers else ""),
                    url=lean_url or "https://leanpub.com/" + handle,
                    snippet="Leanpub: title=" + (lean_title or handle)
                            + (" author=" + lean_author if lean_author else "")
                            + (" readers=" + str(lean_readers) if lean_readers else ""),
                    evidence="api_check", tier=1,
                    data={"class": "identity" if lean_author else "account",
                          "platform": "leanpub",
                          "value": handle,
                          "real_name": lean_author},
                ))
    except Exception:
        pass

    # 4. Buy Me a Coffee (creator support)
    try:
        bmc_resp = await client.get(
            "https://buymeacoffee.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bmc_resp.status_code == 200:
            html3 = bmc_resp.text
            title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            desc_m3 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = title_m3.group(1).strip() if title_m3 else ""
            og_desc3 = desc_m3.group(1).strip() if desc_m3 else ""

            if og_title3 and "Buy" in og_title3:
                # Format: "Buy {Full Name} a Coffee" or "{handle} - Buy Me a Coffee"
                bmc_name = og_title3.replace("Buy ", "").replace(" a Coffee", "").replace("- Buy Me a Coffee", "").strip()
                if bmc_name and bmc_name.lower() != handle.lower() and len(bmc_name) > 2:
                    findings.append(Finding(
                        kind="identity", source="newsletter_deep_intel",
                        title="Buy Me a Coffee: " + bmc_name + " (@" + handle + ")",
                        url="https://buymeacoffee.com/" + handle,
                        snippet="BMAC: name=" + bmc_name
                                + (" tagline=" + og_desc3[:40] if og_desc3 else ""),
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "buymeacoffee",
                              "value": handle,
                              "real_name": bmc_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="newsletter_deep_intel: no creator data for @" + handle)
    return ModuleResult(findings=findings)
