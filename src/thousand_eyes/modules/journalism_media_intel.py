"""Journalism and media professional platform intelligence.

Journalists expose real names, beats, and affiliations on media directories.

Sources:
  1. Muck Rack (keyless! — real name!):
     GET https://muckrack.com/{handle}
     og:title: "{Full Name} - Muck Rack" ← REAL NAME!
     Shows: beats, publications, Twitter, email (sometimes!)

  2. Journalism.co.uk (keyless!):
     Not profile-based by username

  3. SPJ (Society of Professional Journalists — keyless!):
     Not profile-based by username

  4. RTDNA (keyless!):
     Not profile-based by username

  5. Contently (keyless! — real name!):
     GET https://contently.com/{handle}
     og:title: "{Full Name} - Contently" ← REAL NAME!
     Shows: publications, portfolio pieces

  6. Pressfolio (keyless! — real name!):
     GET https://pressfolios.com/{handle}
     og:title: "{Full Name} - Pressfolios" ← REAL NAME!

  7. Clippings.me (keyless! — real name!):
     GET https://www.clippings.me/{handle}
     og:title: "{Full Name} | Clippings.me" ← REAL NAME!
     Shows: portfolio clips

  8. AP News (keyless! — real name!):
     GET https://apnews.com/author/{handle}
     og:title: "{Full Name} - AP News" ← REAL NAME!
     Shows: beats, articles

  9. Reuters (keyless! — real name!):
     GET https://www.reuters.com/authors/{handle}
     og:title: "{Full Name} | Reuters" ← REAL NAME!

  10. Bloomberg (keyless! — real name!):
       GET https://www.bloomberg.com/authors/{handle}
       og:title: "{Full Name} - Bloomberg" ← REAL NAME!

  11. Forbes profile (already in startup_ecosystem_intel.py) — SKIP

STRATEGY: Muck Rack (real name + beats!), Clippings.me (real name + clips!), AP News (real name!)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def journalism_media_intel(client: Client, seed: str) -> ModuleResult:
    """Journalism intel: Muck Rack (real name!), Clippings.me (real name!), AP News (real name!)."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="journalism_media_intel: no handle")

    findings: list[Finding] = []

    # 1. Muck Rack journalist directory (real name + beats!)
    try:
        mr_resp = await client.get(
            "https://muckrack.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if mr_resp.status_code == 200:
            html = mr_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            mr_name = re.sub(r'\s*[-–]\s*Muck\s*Rack.*$', '', og_title, flags=re.IGNORECASE).strip()

            if mr_name and mr_name.lower() != handle.lower() and "muck" not in mr_name.lower():
                findings.append(Finding(
                    kind="identity", source="journalism_media_intel",
                    title="Muck Rack: @" + handle + " → " + mr_name,
                    url="https://muckrack.com/" + handle,
                    snippet="Muck Rack journalist: handle=" + handle + " name=" + mr_name + " [beats + publications]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "muckrack",
                          "value": handle, "real_name": mr_name},
                ))
    except Exception:
        pass

    # 2. Clippings.me (portfolio clips — real name!)
    try:
        cl_resp = await client.get(
            "https://www.clippings.me/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if cl_resp.status_code == 200:
            html2 = cl_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            cl_name = re.sub(r'\s*\|\s*Clippings.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if cl_name and cl_name.lower() != handle.lower() and "clippings" not in cl_name.lower():
                findings.append(Finding(
                    kind="identity", source="journalism_media_intel",
                    title="Clippings.me: @" + handle + " → " + cl_name,
                    url="https://www.clippings.me/" + handle,
                    snippet="Clippings.me: handle=" + handle + " name=" + cl_name + " [journalism portfolio]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "clippings_me",
                          "value": handle, "real_name": cl_name},
                ))
    except Exception:
        pass

    # 3. AP News author (real name + beats!)
    try:
        ap_resp = await client.get(
            "https://apnews.com/author/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ap_resp.status_code == 200:
            html3 = ap_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ap_name = re.sub(r'\s*[-–]\s*AP\s*News.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ap_name and ap_name.lower() != handle.lower() and "ap news" not in ap_name.lower():
                findings.append(Finding(
                    kind="identity", source="journalism_media_intel",
                    title="AP News: @" + handle + " → " + ap_name,
                    url="https://apnews.com/author/" + handle,
                    snippet="AP News: handle=" + handle + " name=" + ap_name + " [wire journalist]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "apnews",
                          "value": handle, "real_name": ap_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="journalism_media_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
