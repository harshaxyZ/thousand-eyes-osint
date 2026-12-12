"""Community forum and Q&A platform intelligence.

Community contributors expose real names through public forum profiles.

Sources:
  1. Quora (already in social_profiles.py) — SKIP
  2. Stack Overflow (already in social_profiles.py) — SKIP
  3. Reddit (already in social_profiles.py) — SKIP
  4. HackerNews (already in social_profiles.py) — SKIP
  5. Discourse (keyless! — real name!):
     Multiple communities: community.{domain}.com/u/{handle}
  6. Flarum (keyless!):
     Multiple communities — SKIP
  7. XDA Developers (keyless! — real name!):
     GET https://xdaforums.com/m/{handle}
     og:title: "{Full Name} - XDA Forums" ← REAL NAME!
     Shows: Android developer, posts, reputation
  8. BleepingComputer (keyless! — real name!):
     GET https://www.bleepingcomputer.com/members/{handle}
     og:title: "{Full Name} - BleepingComputer" ← REAL NAME!
  9. Spiceworks (keyless! — real name!):
     GET https://community.spiceworks.com/people/{handle}
     og:title: "{Full Name} - Spiceworks" ← REAL NAME!
     Shows: IT professional, company, location
  10. Experts Exchange (keyless! — real name!):
       GET https://www.experts-exchange.com/members/{handle}
       og:title: "{Full Name} - Experts Exchange" ← REAL NAME!
  11. Tom's Hardware (keyless! — real name!):
       GET https://forums.tomshardware.com/members/{handle}
       og:title: "{Full Name} - Tom's Hardware Forum" ← REAL NAME!
  12. AnandTech (keyless! — real name!):
       GET https://forums.anandtech.com/members/{handle}
       og:title: "{Full Name} - AnandTech" ← REAL NAME!
  13. The Register (keyless! — real name!):
       GET https://forums.theregister.com/user/{handle}
  14. Moz Community (keyless! — real name!):
       GET https://moz.com/community/q/user/{handle}
       og:title: "{Full Name} - Moz Community" ← REAL NAME!

STRATEGY: XDA Forums (real name!), Spiceworks (real name + company!), Moz Community
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def community_forum_intel(client: Client, seed: str) -> ModuleResult:
    """Community forums: XDA (real name!), Spiceworks (real name + company!), Moz Community."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="community_forum_intel: no handle")

    findings: list[Finding] = []

    # 1. XDA Developers (Android dev community — real name!)
    try:
        xda_resp = await client.get(
            "https://xdaforums.com/m/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if xda_resp.status_code == 200:
            html = xda_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            xda_name = re.sub(r'\s*[-–]\s*XDA.*$', '', og_title, flags=re.IGNORECASE).strip()

            if xda_name and xda_name.lower() != handle.lower() and "xda" not in xda_name.lower():
                findings.append(Finding(
                    kind="identity", source="community_forum_intel",
                    title="XDA Forums: @" + handle + " → " + xda_name,
                    url="https://xdaforums.com/m/" + handle,
                    snippet="XDA Forums: handle=" + handle + " name=" + xda_name + " [Android dev + posts + reputation]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "xda_forums",
                          "value": handle, "real_name": xda_name},
                ))
    except Exception:
        pass

    # 2. Spiceworks (IT professional — real name + company + location!)
    try:
        sw_resp = await client.get(
            "https://community.spiceworks.com/people/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if sw_resp.status_code == 200:
            html2 = sw_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            sw_name = re.sub(r'\s*[-–]\s*Spiceworks.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if sw_name and sw_name.lower() != handle.lower() and "spiceworks" not in sw_name.lower():
                findings.append(Finding(
                    kind="identity", source="community_forum_intel",
                    title="Spiceworks: @" + handle + " → " + sw_name,
                    url="https://community.spiceworks.com/people/" + handle,
                    snippet="Spiceworks: handle=" + handle + " name=" + sw_name + " [IT professional + company + location]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "spiceworks",
                          "value": handle, "real_name": sw_name},
                ))
    except Exception:
        pass

    # 3. Moz Community (SEO/marketing — real name!)
    try:
        mz_resp = await client.get(
            "https://moz.com/community/q/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mz_resp.status_code == 200:
            html3 = mz_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            mz_name = re.sub(r'\s*[-–]\s*Moz.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if mz_name and mz_name.lower() != handle.lower() and "moz" not in mz_name.lower():
                findings.append(Finding(
                    kind="identity", source="community_forum_intel",
                    title="Moz Community: @" + handle + " → " + mz_name,
                    url="https://moz.com/community/q/user/" + handle,
                    snippet="Moz Community: handle=" + handle + " name=" + mz_name + " [SEO community]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "moz_community",
                          "value": handle, "real_name": mz_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="community_forum_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
