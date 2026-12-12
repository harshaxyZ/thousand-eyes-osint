"""Media aggregation and content syndication intelligence.

Syndication platforms and aggregators expose identity through content attribution.

Sources:
  1. Flipboard (keyless!):
     GET https://flipboard.com/@{handle}
     og:title: "{Full Name} on Flipboard" ← REAL NAME!
     Shows: topics, followers

  2. Pocket (keyless!):
     GET https://getpocket.com/u/{handle}
     og:title: "{handle}'s Pocket" (not real name usually)
     But: saved article topics reveal interests

  3. Mix.com (StumbleUpon successor — keyless!):
     GET https://mix.com/{handle}
     og:title: "{Full Name} - Mix" ← REAL NAME!

  4. Pinterest (keyless! — already in pinterest_deep_intel.py) — SKIP

  5. Buffer (social media scheduling — keyless!):
     GET https://buffer.com/{handle}
     Not public

  6. Hootsuite (requires auth) — SKIP

  7. IFTTT (If This Then That — keyless!):
     GET https://ifttt.com/{handle}
     og:title: "{handle} - IFTTT" (not real name)
     But: linked accounts visible!

  8. Zapier (requires auth) — SKIP

  9. Feedly (keyless!):
     GET https://feedly.com/u/{handle}
     Not publicly searchable

  10. Instapaper (keyless!):
       GET https://www.instapaper.com/u/{handle}
       Not public

  11. Raindrop.io (keyless!):
       GET https://raindrop.io/{handle}
       og:title: "{Full Name}'s bookmarks" ← REAL NAME!

  12. Wakelet (content curation — keyless!):
       GET https://wakelet.com/@{handle}
       og:title: "{Full Name} - Wakelet" ← REAL NAME!

  13. Scoop.it (content curation — keyless!):
       GET https://www.scoop.it/u/{handle}
       og:title: "{Full Name} - Scoop.it" ← REAL NAME!

  14. Paper.li (keyless!):
       GET https://paper.li/e-1/{handle}
       Newsletter-style content aggregation

  15. Listy (list curation):
       GET https://listy.is/{handle}

  16. Stacker (keyless!):
       News aggregation

  17. Alltop (keyless!):
       Blog aggregation

  18. BuzzSumo (requires auth) — SKIP

STRATEGY: Flipboard (real name!), Wakelet (real name!), Scoop.it (real name!), Raindrop.io (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def media_aggregation_intel(client: Client, seed: str) -> ModuleResult:
    """Media aggregation intel: Flipboard (real name!), Wakelet (real name!), Scoop.it."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="media_aggregation_intel: no handle")

    findings: list[Finding] = []

    # 1. Flipboard (real name!)
    try:
        fb_resp = await client.get(
            "https://flipboard.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if fb_resp.status_code == 200:
            html = fb_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            fb_name = re.sub(r'\s+on\s+Flipboard.*$', '', og_title, flags=re.IGNORECASE).strip()

            if fb_name and fb_name.lower() != handle.lower() and "flipboard" not in fb_name.lower():
                findings.append(Finding(
                    kind="identity", source="media_aggregation_intel",
                    title="Flipboard: @" + handle + " → " + fb_name,
                    url="https://flipboard.com/@" + handle,
                    snippet="Flipboard: handle=" + handle + " name=" + fb_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "flipboard",
                          "value": handle,
                          "real_name": fb_name},
                ))
    except Exception:
        pass

    # 2. Wakelet (content curation — real name!)
    try:
        wk_resp = await client.get(
            "https://wakelet.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if wk_resp.status_code == 200:
            html2 = wk_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            wk_name = re.sub(r'\s*[-–]\s*Wakelet.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if wk_name and wk_name.lower() != handle.lower() and "wakelet" not in wk_name.lower():
                findings.append(Finding(
                    kind="identity", source="media_aggregation_intel",
                    title="Wakelet: @" + handle + " → " + wk_name,
                    url="https://wakelet.com/@" + handle,
                    snippet="Wakelet: handle=" + handle + " name=" + wk_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "wakelet",
                          "value": handle,
                          "real_name": wk_name},
                ))
    except Exception:
        pass

    # 3. Scoop.it (content curation — real name!)
    try:
        sc_resp = await client.get(
            "https://www.scoop.it/u/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sc_resp.status_code == 200:
            html3 = sc_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            sc_name = re.sub(r'\s*[-–]\s*Scoop\.it.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if sc_name and sc_name.lower() != handle.lower() and "scoop" not in sc_name.lower():
                findings.append(Finding(
                    kind="identity", source="media_aggregation_intel",
                    title="Scoop.it: @" + handle + " → " + sc_name,
                    url="https://www.scoop.it/u/" + handle,
                    snippet="Scoop.it: handle=" + handle + " name=" + sc_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "scoopIt",
                          "value": handle,
                          "real_name": sc_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="media_aggregation_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
