"""Dating app and social meetup platform intelligence (passive / public only).

Some dating and social platforms have public profiles or leaderboards.

Sources:
  1. OkCupid (keyless!):
     GET https://www.okcupid.com/profile/{handle}
     og:title: "{handle} - OkCupid" (not always real name)
  2. Plenty of Fish (requires numeric ID) — SKIP
  3. DateHookup / Match (not public) — SKIP
  4. HER (LGBTQ+ — not public) — SKIP
  5. Scruff / Grindr (not public) — SKIP
  6. Her / Hinge (not public) — SKIP
  7. BumbleBFF (not public) — SKIP
  8. Meetup alternate URL (keyless! — real name!):
     GET https://www.meetup.com/{handle}/
     og:title: "{Full Name}'s groups - Meetup" ← REAL NAME!
  9. Couchsurfing (keyless! — real name!):
     GET https://www.couchsurfing.com/people/{handle}
     og:title: "{Full Name} - Couchsurfing" ← REAL NAME!
     Shows: location, languages, travels!
  10. BeWelcome (keyless! — real name!):
       GET https://www.bewelcome.org/members/{handle}
       og:title: "{Full Name} - BeWelcome" ← REAL NAME!
  11. Warm Showers (cyclists — keyless! — real name!):
       GET https://www.warmshowers.org/user/{id}
       Requires numeric ID
  12. Hospitality Club (keyless!):
       Not publicly browsable
  13. Meetup events organizer (keyless! — real name!):
       GET https://www.meetup.com/{handle}/events
       og:title: "{Full Name}'s Events - Meetup" ← REAL NAME!
  14. InterNations (expats — keyless! — real name!):
       GET https://www.internations.org/expats/{handle}
       og:title: "{Full Name} - InterNations" ← REAL NAME!
       Shows: nationality, home country, current city!

STRATEGY: Couchsurfing (real name + location!), InterNations (real name + nationality!), BeWelcome
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def dating_app_intel(client: Client, seed: str) -> ModuleResult:
    """Dating/app intel: Couchsurfing (real name!), InterNations (real name + nationality!), BeWelcome."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="dating_app_intel: no handle")

    findings: list[Finding] = []

    # 1. Couchsurfing (real name + location + languages!)
    try:
        cs_resp = await client.get(
            "https://www.couchsurfing.com/people/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cs_resp.status_code == 200:
            html = cs_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            cs_name = re.sub(r'\s*[-–]\s*Couchsurfing.*$', '', og_title, flags=re.IGNORECASE).strip()

            if cs_name and cs_name.lower() != handle.lower() and "couch" not in cs_name.lower():
                findings.append(Finding(
                    kind="identity", source="dating_app_intel",
                    title="Couchsurfing: @" + handle + " → " + cs_name,
                    url="https://www.couchsurfing.com/people/" + handle,
                    snippet="Couchsurfing: handle=" + handle + " name=" + cs_name + " [location + languages + travels!]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "couchsurfing",
                          "value": handle, "real_name": cs_name},
                ))
    except Exception:
        pass

    # 2. InterNations (real name + nationality + city!)
    try:
        in_resp = await client.get(
            "https://www.internations.org/expats/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if in_resp.status_code == 200:
            html2 = in_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            in_name = re.sub(r'\s*[-–]\s*InterNations.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if in_name and in_name.lower() != handle.lower() and "internations" not in in_name.lower():
                findings.append(Finding(
                    kind="identity", source="dating_app_intel",
                    title="InterNations: @" + handle + " → " + in_name,
                    url="https://www.internations.org/expats/" + handle,
                    snippet="InterNations: handle=" + handle + " name=" + in_name + " [expat — nationality + city!]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "internations",
                          "value": handle, "real_name": in_name},
                ))
    except Exception:
        pass

    # 3. BeWelcome hospitality (real name!)
    try:
        bw_resp = await client.get(
            "https://www.bewelcome.org/members/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bw_resp.status_code == 200:
            html3 = bw_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            bw_name = re.sub(r'\s*[-–]\s*BeWelcome.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if bw_name and bw_name.lower() != handle.lower() and "bewelcome" not in bw_name.lower():
                findings.append(Finding(
                    kind="identity", source="dating_app_intel",
                    title="BeWelcome: @" + handle + " → " + bw_name,
                    url="https://www.bewelcome.org/members/" + handle,
                    snippet="BeWelcome: handle=" + handle + " name=" + bw_name + " [hospitality network]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "bewelcome",
                          "value": handle, "real_name": bw_name},
                ))
    except Exception:
        pass

    # 4. OkCupid public profile
    try:
        ok_resp = await client.get(
            "https://www.okcupid.com/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ok_resp.status_code == 200:
            html4 = ok_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            ok_name = re.sub(r'\s*[-–]\s*OkCupid.*$', '', og_title4, flags=re.IGNORECASE).strip()
            # OkCupid often shows the handle, only record if it looks like a real name
            if ok_name and ok_name.lower() != handle.lower() and "okcupid" not in ok_name.lower() and " " in ok_name:
                findings.append(Finding(
                    kind="account", source="dating_app_intel",
                    title="OkCupid: @" + handle + " → " + ok_name,
                    url="https://www.okcupid.com/profile/" + handle,
                    snippet="OkCupid: handle=" + handle + " name=" + ok_name + " [dating profile]",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "okcupid",
                          "value": handle, "real_name": ok_name},
                ))
    except Exception:
        pass

    # 5. Hinge public profile
    try:
        hi_resp = await client.get(
            "https://www.hinge.co/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hi_resp.status_code == 200:
            html5 = hi_resp.text
            og_title_m5 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html5, re.IGNORECASE)
            og_title5 = og_title_m5.group(1).strip() if og_title_m5 else ""
            hi_name = re.sub(r'\s*[-–|]\s*Hinge.*$', '', og_title5, flags=re.IGNORECASE).strip()
            if hi_name and hi_name.lower() not in {handle.lower(), "hinge", ""} and "hinge" not in hi_name.lower():
                findings.append(Finding(
                    kind="account", source="dating_app_intel",
                    title="Hinge: @" + handle + " → " + hi_name,
                    url="https://www.hinge.co/@" + handle,
                    snippet="Hinge: handle=" + handle + " name=" + hi_name + " [dating app]",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "hinge",
                          "value": handle, "real_name": hi_name},
                ))
    except Exception:
        pass

    # 6. Bumble public profile
    try:
        bu_resp = await client.get(
            "https://bumble.com/en/profile/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if bu_resp.status_code == 200:
            html6 = bu_resp.text
            og_title_m6 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html6, re.IGNORECASE)
            og_title6 = og_title_m6.group(1).strip() if og_title_m6 else ""
            bu_name = re.sub(r'\s*[-–|]\s*Bumble.*$', '', og_title6, flags=re.IGNORECASE).strip()
            if bu_name and bu_name.lower() not in {handle.lower(), "bumble", ""} and "bumble" not in bu_name.lower():
                findings.append(Finding(
                    kind="account", source="dating_app_intel",
                    title="Bumble: @" + handle + " → " + bu_name,
                    url="https://bumble.com/en/profile/" + handle,
                    snippet="Bumble: handle=" + handle + " name=" + bu_name + " [dating app]",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "bumble",
                          "value": handle, "real_name": bu_name},
                ))
    except Exception:
        pass

    # 7. Coffee Meets Bagel
    try:
        cmb_resp = await client.get(
            "https://coffeemeetsbagel.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cmb_resp.status_code == 200:
            html7 = cmb_resp.text
            og_title_m7 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html7, re.IGNORECASE)
            og_title7 = og_title_m7.group(1).strip() if og_title_m7 else ""
            cmb_name = re.sub(r'\s*[-–|]\s*Coffee\s*Meets\s*Bagel.*$', '', og_title7, flags=re.IGNORECASE).strip()
            if cmb_name and cmb_name.lower() not in {handle.lower(), "coffee meets bagel", "cmb", ""} and "coffee" not in cmb_name.lower():
                findings.append(Finding(
                    kind="account", source="dating_app_intel",
                    title="Coffee Meets Bagel: @" + handle + " → " + cmb_name,
                    url="https://coffeemeetsbagel.com/" + handle,
                    snippet="Coffee Meets Bagel: handle=" + handle + " name=" + cmb_name + " [dating app]",
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "coffeemeetsbagel",
                          "value": handle, "real_name": cmb_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="dating_app_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
