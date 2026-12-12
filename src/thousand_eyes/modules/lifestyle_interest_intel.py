"""Lifestyle and interest platform intelligence.

Hobby/interest platforms often show real names and reveal personal interests.

Sources:
  1. Goodreads (keyless!):
     GET https://www.goodreads.com/{handle}
     og:title: "{Name}'s Profile | Goodreads" or "{Name} | Goodreads"
     Note: handle can be numeric ID or username

  2. Untappd (beer check-ins — keyless!):
     GET https://untappd.com/user/{handle}
     og:title: "{Full Name} - Untappd" ← REAL NAME!
     Shows: home city, beers drank, badges

  3. Vivino (wine — keyless!):
     GET https://www.vivino.com/users/{handle}
     og:title: "{Full Name} | Vivino" ← REAL NAME!

  4. Strava (running/cycling — keyless!):
     GET https://www.strava.com/athletes/{handle}
     og:title: "{Full Name} | Strava" ← REAL NAME!
     Shows: location, sport type, stats

  5. Last.fm (music scrobbling — keyless!):
     GET https://www.last.fm/user/{handle}
     og:title: "{handle} – Last.fm" (usually no real name, but shows musical taste)

STRATEGY: Untappd + Vivino + Strava all expose real names; Goodreads exposes reading interests
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def lifestyle_interest_intel(client: Client, seed: str) -> ModuleResult:
    """Lifestyle intel: Untappd (real name + city!), Strava (real name!), Vivino (real name!), Goodreads."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="lifestyle_interest_intel: no handle")

    findings: list[Finding] = []

    # 1. Goodreads
    try:
        gr_resp = await client.get(
            "https://www.goodreads.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gr_resp.status_code == 200:
            html = gr_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            # Format: "{Name}'s Profile | Goodreads" or "{Name} | Goodreads"
            gr_name = re.sub(r"'s Profile.*$", '', og_title, flags=re.IGNORECASE).strip()
            gr_name = re.sub(r'\s*\|\s*Goodreads.*$', '', gr_name, flags=re.IGNORECASE).strip()

            if gr_name and gr_name.lower() != handle.lower() and "goodreads" not in gr_name.lower():
                findings.append(Finding(
                    kind="identity", source="lifestyle_interest_intel",
                    title="Goodreads: @" + handle + " → " + gr_name,
                    url="https://www.goodreads.com/" + handle,
                    snippet="Goodreads: handle=" + handle + " name=" + gr_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "goodreads",
                          "value": handle,
                          "real_name": gr_name},
                ))
    except Exception:
        pass

    # 2. Untappd (beer check-ins — real name + city!)
    try:
        ut_resp = await client.get(
            "https://untappd.com/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ut_resp.status_code == 200:
            html2 = ut_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            # Format: "{Full Name} - Untappd"
            ut_name = re.sub(r'\s*[-–]\s*Untappd.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if ut_name and ut_name.lower() != handle.lower() and "untappd" not in ut_name.lower():
                findings.append(Finding(
                    kind="identity", source="lifestyle_interest_intel",
                    title="Untappd: @" + handle + " → " + ut_name,
                    url="https://untappd.com/user/" + handle,
                    snippet="Untappd: handle=" + handle + " name=" + ut_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "untappd",
                          "value": handle,
                          "real_name": ut_name},
                ))
    except Exception:
        pass

    # 3. Vivino (wine ratings — real name!)
    try:
        vi_resp = await client.get(
            "https://www.vivino.com/users/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if vi_resp.status_code == 200:
            html3 = vi_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            vi_name = re.sub(r'\s*\|\s*Vivino.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if vi_name and vi_name.lower() != handle.lower() and "vivino" not in vi_name.lower():
                findings.append(Finding(
                    kind="identity", source="lifestyle_interest_intel",
                    title="Vivino: @" + handle + " → " + vi_name,
                    url="https://www.vivino.com/users/" + handle,
                    snippet="Vivino: handle=" + handle + " name=" + vi_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "vivino",
                          "value": handle,
                          "real_name": vi_name},
                ))
    except Exception:
        pass

    # 4. Strava (running/cycling — real name!)
    try:
        st_resp = await client.get(
            "https://www.strava.com/athletes/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if st_resp.status_code == 200:
            html4 = st_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            # Format: "{Full Name} | Strava"
            st_name = re.sub(r'\s*\|\s*Strava.*$', '', og_title4, flags=re.IGNORECASE).strip()

            if st_name and st_name.lower() != handle.lower() and "strava" not in st_name.lower():
                findings.append(Finding(
                    kind="identity", source="lifestyle_interest_intel",
                    title="Strava: @" + handle + " → " + st_name,
                    url="https://www.strava.com/athletes/" + handle,
                    snippet="Strava: handle=" + handle + " name=" + st_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "strava",
                          "value": handle,
                          "real_name": st_name},
                ))
    except Exception:
        pass

    # 5. Last.fm (music — usually no real name but shows musical taste)
    try:
        lf_resp = await client.get(
            "https://www.last.fm/user/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if lf_resp.status_code == 200:
            html5 = lf_resp.text
            og_title_m5 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html5, re.IGNORECASE)
            og_desc_m5 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html5, re.IGNORECASE)
            og_title5 = og_title_m5.group(1).strip() if og_title_m5 else ""
            og_desc5 = og_desc_m5.group(1).strip() if og_desc_m5 else ""
            # Format: "{handle} – Last.fm"
            lf_name = re.sub(r'\s*[–-]\s*Last\.fm.*$', '', og_title5, flags=re.IGNORECASE).strip()

            if lf_name and "last.fm" not in lf_name.lower():
                findings.append(Finding(
                    kind="account", source="lifestyle_interest_intel",
                    title="Last.fm: @" + handle + (" desc=" + og_desc5[:40] if og_desc5 else ""),
                    url="https://www.last.fm/user/" + handle,
                    snippet="Last.fm: handle=" + handle
                            + (" desc=" + og_desc5[:60] if og_desc5 else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "lastfm",
                          "value": handle},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="lifestyle_interest_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
