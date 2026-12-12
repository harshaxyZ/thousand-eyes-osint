"""Snapchat deep intelligence — public profile scraping.

Snapchat has 400M+ daily users. Some data IS public.

Sources:
  1. Snapchat public profile (keyless!):
     GET https://www.snapchat.com/add/{handle}
     og:title: "{Full Name} (@{handle})" ← REAL NAME!
     og:description: "{subscriber count} Subscribers"
     og:image: Bitmoji avatar

  2. Snapchat Maps (Snap Map — keyless!):
     Public stories on the map, but no handle-specific endpoint

  3. Story metrics (requires Snapchat app) — SKIP

  4. Snap Creator API (public stories!):
     GET https://story.snapchat.com/p/{handle}
     Returns: public story, subscriber count

  5. Spotlight (public TikTok-like):
     Not easily scraped via public API

  6. Ghost / cached profile data:
     Wayback sometimes has Snapchat profile screenshots
     Already covered via wayback arm

  7. SnapScraper (open source tool) — mirrors:
     https://www.snap-public-profile.com/{handle}

  8. Username checkers — only tell if exists, not data

STRATEGY: og:title on /add/{handle} has real name + subscriber count!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def snapchat_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Snapchat deep intel: public profile (REAL NAME + subscriber count!), story check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="snapchat_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. Snapchat /add/ profile page (keyless! — real name in og:title!)
    try:
        sc_resp = await client.get(
            "https://www.snapchat.com/add/" + handle,
            headers={"User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)",
                     "Accept": "text/html"},
        )
        if sc_resp.status_code == 200:
            html = sc_resp.text
            # og:title: "Full Name (@handle)"
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html, re.IGNORECASE)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # Extract name from "Full Name (@handle)" pattern
            name_m = re.match(r'^(.+?)\s*\(@[^)]+\)', og_title)
            sc_name = name_m.group(1).strip() if name_m else og_title.replace(" on Snapchat", "").strip()

            # Subscriber count in og:description: "X Subscribers"
            subs_m = re.search(r'(\d[\d,]+)\s*Subscribers', og_desc, re.IGNORECASE)
            subs = subs_m.group(1) if subs_m else ""

            if sc_name and sc_name.lower() != handle.lower() and "snapchat" not in sc_name.lower():
                findings.append(Finding(
                    kind="identity", source="snapchat_deep_intel",
                    title="Snapchat: @" + handle + " → " + sc_name
                          + (" (" + subs + " subs)" if subs else ""),
                    url="https://www.snapchat.com/add/" + handle,
                    snippet="Snapchat: handle=" + handle
                            + " name=" + sc_name
                            + (" subscribers=" + subs if subs else ""),
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "snapchat",
                          "value": handle,
                          "real_name": sc_name,
                          "subscribers": subs},
                ))
    except Exception:
        pass

    # 2. Snapchat story / public profile
    try:
        story_resp = await client.get(
            "https://story.snapchat.com/p/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if story_resp.status_code == 200:
            html2 = story_resp.text
            story_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            story_title = story_title_m.group(1).strip() if story_title_m else ""

            if story_title and not any(f.url.endswith("/" + handle) for f in findings):
                findings.append(Finding(
                    kind="signal", source="snapchat_deep_intel",
                    title="Snapchat Story: @" + handle,
                    url="https://story.snapchat.com/p/" + handle,
                    snippet="Snapchat story: handle=" + handle
                            + (" title=" + story_title if story_title else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "snapchat",
                          "value": handle},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="snapchat_deep_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
