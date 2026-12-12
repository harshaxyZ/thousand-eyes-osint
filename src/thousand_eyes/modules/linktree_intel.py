"""Link-in-bio aggregator intelligence — Linktree, Carrd, About.me, Beacons, etc.

Link-in-bio pages are GOLD for OSINT:
- They're DESIGNED to aggregate all of a person's online presence in one place
- They reveal platforms the person is on that you might never find otherwise
- They often contain real name, bio, location
- Each link on the page is a confirmed account URL

Sources:
  1. Linktree (keyless!):
     GET https://linktr.ee/{handle}
     og:title: "{Full Name} | Linktree" ← REAL NAME!
     og:description: has bio text!
     Page source has JSON: { links: [{url, title}], ...profile: {name, bio, ...} }

  2. Carrd.co (keyless!):
     GET https://{handle}.carrd.co
     og:title: "{Full Name}" ← REAL NAME!
     Personal portfolio/landing pages

  3. About.me (keyless!):
     GET https://about.me/{handle}
     og:title: "{Full Name} - About.me" ← REAL NAME!
     og:description: has tagline/bio

  4. Beacons.ai (keyless!):
     GET https://beacons.ai/{handle}
     og:title: "{Full Name} | Beacons" ← REAL NAME!

  5. Stan.store (keyless!):
     GET https://stan.store/{handle}
     og:title: "{Full Name}" ← REAL NAME!

  6. Milkshake (mobile-first link bio):
     GET https://{handle}.msha.ke
     og:title: "{Full Name}"

  7. Campsite.bio (keyless!):
     GET https://campsite.bio/{handle}
     og:title: "{Full Name} | Campsite.bio" ← REAL NAME!

  8. Lnk.bio (keyless!):
     GET https://lnk.bio/{handle}
     og:title: "{Full Name} - lnk.bio" ← REAL NAME!

  9. Tap.bio (keyless!):
     GET https://tap.bio/@{handle}

  10. Bio.link (keyless!):
       GET https://bio.link/{handle}
       og:title: "{Full Name}" ← REAL NAME!

STRATEGY: Linktree (og: metadata + JSON links = FULL LINK LIST!), About.me, Beacons, Bio.link
"""
from __future__ import annotations

import json
import re

from ..http import Client
from ..models import Finding, ModuleResult


async def linktree_intel(client: Client, seed: str) -> ModuleResult:
    """Link-in-bio intel: Linktree (name + all links!), About.me, Beacons.ai, Bio.link."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="linktree_intel: no handle")

    findings: list[Finding] = []

    # 1. Linktree — GOLD: og metadata + JSON profile with ALL LINKS
    try:
        lt_resp = await client.get(
            "https://linktr.ee/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lt_resp.status_code == 200:
            html = lt_resp.text

            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            lt_name = re.sub(r'\s*\|\s*Linktree.*$', '', og_title, flags=re.IGNORECASE).strip()

            # Try to extract links from JSON in page
            links_found: list[str] = []
            json_m = re.search(r'__NEXT_DATA__["\s]*=["\s]*({.+?})\s*</script>', html, re.DOTALL)
            if json_m:
                try:
                    page_data = json.loads(json_m.group(1))
                    links_raw = (
                        page_data
                        .get("props", {})
                        .get("pageProps", {})
                        .get("account", {})
                        .get("links", [])
                    )
                    for link in links_raw[:10]:
                        url = link.get("url") or link.get("deepLink") or ""
                        if url and url.startswith("http"):
                            links_found.append(url)
                except Exception:
                    pass

            if lt_name and lt_name.lower() != handle.lower() and "linktree" not in lt_name.lower():
                # Emit first link as a lead if it's a social profile
                emit = None
                for lnk in links_found:
                    domain_m = re.search(r'https?://(?:www\.)?([^/?#]+)', lnk)
                    if domain_m:
                        dom = domain_m.group(1).lower()
                        if any(s in dom for s in ["twitter.com", "instagram.com", "youtube.com",
                                                   "tiktok.com", "github.com", "twitch.tv"]):
                            handle_m = re.search(r'(?:twitter|instagram|youtube|tiktok|github|twitch)\.[a-z]+/([^/?#]+)', lnk)
                            if handle_m:
                                emit = {"kind": "handle", "value": handle_m.group(1)}
                                break

                link_summary = "; ".join(links_found[:5])

                findings.append(Finding(
                    kind="identity", source="linktree_intel",
                    title="Linktree: @" + handle + " → " + lt_name
                          + (" (" + str(len(links_found)) + " links)" if links_found else ""),
                    url="https://linktr.ee/" + handle,
                    snippet="Linktree: handle=" + handle
                            + " name=" + lt_name
                            + (" bio=" + og_desc[:40] if og_desc else "")
                            + (" links=" + link_summary[:60] if link_summary else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "linktree",
                          "value": handle,
                          "real_name": lt_name,
                          "links": links_found[:10]},
                    emit_lead=emit,
                ))
    except Exception:
        pass

    # 2. About.me (real name + bio!)
    try:
        am_resp = await client.get(
            "https://about.me/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if am_resp.status_code == 200:
            html2 = am_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            og_desc2 = og_desc_m2.group(1).strip() if og_desc_m2 else ""
            am_name = re.sub(r'\s*[-–]\s*About\.me.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if am_name and am_name.lower() != handle.lower() and "about.me" not in am_name.lower():
                findings.append(Finding(
                    kind="identity", source="linktree_intel",
                    title="About.me: @" + handle + " → " + am_name,
                    url="https://about.me/" + handle,
                    snippet="About.me: handle=" + handle
                            + " name=" + am_name
                            + (" bio=" + og_desc2[:40] if og_desc2 else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "aboutme",
                          "value": handle,
                          "real_name": am_name},
                ))
    except Exception:
        pass

    # 3. Beacons.ai (real name!)
    try:
        bc_resp = await client.get(
            "https://beacons.ai/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bc_resp.status_code == 200:
            html3 = bc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            bc_name = re.sub(r'\s*\|\s*Beacons.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if bc_name and bc_name.lower() != handle.lower() and "beacons" not in bc_name.lower():
                findings.append(Finding(
                    kind="identity", source="linktree_intel",
                    title="Beacons.ai: @" + handle + " → " + bc_name,
                    url="https://beacons.ai/" + handle,
                    snippet="Beacons: handle=" + handle + " name=" + bc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "beacons",
                          "value": handle,
                          "real_name": bc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="linktree_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
