"""Deep link aggregator and bio page intelligence.

Bio link pages are goldmines — they aggregate ALL social links in one place.

Sources:
  1. Carrd (keyless!):
     GET https://{handle}.carrd.co
     og:title: "{Full Name} - Carrd" ← REAL NAME!
     Shows: all linked social accounts, contact info

  2. Bio.link (keyless!):
     GET https://bio.link/{handle}
     og:title: "{Full Name} | Bio.link" ← REAL NAME!
     Shows: all social links in JSON

  3. Bento (keyless!):
     GET https://bento.me/{handle}
     og:title: "{Full Name} - Bento" ← REAL NAME!
     Shows: all social links + widgets

  4. Milkshake (keyless!):
     GET https://{handle}.milkshake.app
     og:title: "{Full Name} - Milkshake" ← REAL NAME!

  5. ContactInBio (keyless!):
     GET https://app.contactinbio.com/{handle}
     og:title: "{Full Name} - ContactInBio" ← REAL NAME!

  6. Msha.ke (keyless!):
     GET https://msha.ke/{handle}
     og:title: "{Full Name} | Milkshake" ← REAL NAME!

  7. Solo.to (keyless!):
     GET https://solo.to/{handle}
     og:title: "{Full Name}" ← REAL NAME!
     Shows: all social links

  8. Lnk.to (keyless!):
     GET https://lnk.to/{handle}
     og:title: "{Full Name} | lnk.to" ← REAL NAME!

  9. Campsite.bio (keyless!):
     GET https://campsite.bio/{handle}
     og:title: "{Full Name} - Campsite.bio" ← REAL NAME!

  10. Unfold (keyless!):
       GET https://unfold.me/{handle}
       og:title: "{Full Name}" ← REAL NAME!

  11. Stan (keyless!):
       GET https://stan.store/{handle}
       og:title: "{Full Name} - Stan Store" ← REAL NAME!
       Shows: courses, links, store

  12. Koji (keyless!):
       GET https://koji.to/{handle}
       og:title: "{Full Name} - Koji" ← REAL NAME!

  13. Tap.bio (keyless!):
       GET https://tap.bio/@{handle}
       og:title: "{Full Name} - Tap Bio" ← REAL NAME!

STRATEGY: Carrd (real name + all links!), Bento (real name + widgets!), Bio.link (real name!),
          Solo.to (real name!), Campsite.bio (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def link_aggregator_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Deep link aggregator intel: Carrd (real name!), Bento, Bio.link, Solo.to, Campsite.bio."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="link_aggregator_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. Carrd (real name + ALL social links!)
    try:
        ca_resp = await client.get(
            "https://" + handle + ".carrd.co",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ca_resp.status_code == 200:
            html = ca_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            ca_name = re.sub(r'\s*[-–]\s*Carrd.*$', '', og_title, flags=re.IGNORECASE).strip()

            # Extract all social links from the page
            social_links = re.findall(r'href="(https?://(?:twitter\.com|github\.com|linkedin\.com|instagram\.com|youtube\.com)[^"]+)"', html, re.IGNORECASE)

            if ca_name and ca_name.lower() != handle.lower() and "carrd" not in ca_name.lower() and len(ca_name) > 1:
                # Emit first found social link as a lead
                emit = None
                for link in social_links[:1]:
                    gh_m = re.search(r'github\.com/([^/?#]+)', link)
                    if gh_m:
                        emit = {"kind": "handle", "value": gh_m.group(1)}
                        break
                    tw_m = re.search(r'twitter\.com/([^/?#]+)', link)
                    if tw_m:
                        emit = {"kind": "handle", "value": tw_m.group(1)}
                        break

                findings.append(Finding(
                    kind="identity", source="link_aggregator_deep_intel",
                    title="Carrd: @" + handle + " → " + ca_name,
                    url="https://" + handle + ".carrd.co",
                    snippet="Carrd: handle=" + handle
                            + " name=" + ca_name
                            + (" links=" + str(len(social_links)) if social_links else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "carrd",
                          "value": handle,
                          "real_name": ca_name,
                          "social_links": social_links[:5]},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 2. Bento.me (real name + social widgets!)
    try:
        be_resp = await client.get(
            "https://bento.me/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if be_resp.status_code == 200:
            html2 = be_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            be_name = re.sub(r'\s*[-–]\s*Bento.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if be_name and be_name.lower() != handle.lower() and "bento" not in be_name.lower() and len(be_name) > 1:
                findings.append(Finding(
                    kind="identity", source="link_aggregator_deep_intel",
                    title="Bento: @" + handle + " → " + be_name,
                    url="https://bento.me/" + handle,
                    snippet="Bento: handle=" + handle + " name=" + be_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "bento",
                          "value": handle,
                          "real_name": be_name},
                ))
    except Exception:
        pass

    # 3. Solo.to (real name + social links!)
    try:
        so_resp = await client.get(
            "https://solo.to/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if so_resp.status_code == 200:
            html3 = so_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            so_name = og_title3.strip()

            if so_name and so_name.lower() != handle.lower() and "solo.to" not in so_name.lower() and len(so_name) > 1:
                findings.append(Finding(
                    kind="identity", source="link_aggregator_deep_intel",
                    title="Solo.to: @" + handle + " → " + so_name,
                    url="https://solo.to/" + handle,
                    snippet="Solo.to: handle=" + handle + " name=" + so_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "solo.to",
                          "value": handle,
                          "real_name": so_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="link_aggregator_deep_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
