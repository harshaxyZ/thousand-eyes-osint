"""Art and creative platform intelligence (passive / public only).

Artists and creatives expose real identities through art portfolio platforms.

Sources:
  1. DeviantArt (keyless!):
     GET https://www.deviantart.com/{handle}
     og:title: "{Full Name} on DeviantArt" ← REAL NAME!
     Shows: gallery, watchers, deviations

  2. ArtStation (keyless!):
     GET https://www.artstation.com/{handle}
     og:title: "{Full Name} - Portfolio" or "{Full Name} | ArtStation"
     Shows: portfolio, job title, software skills

  3. Redbubble (keyless!):
     GET https://www.redbubble.com/people/{handle}
     og:title: "{Full Name}'s Art - Redbubble" or "{Full Name} | Redbubble"
     Shows: artist portfolio

  4. Society6 (keyless!):
     GET https://society6.com/{handle}
     og:title: "{Full Name}'s Art" or "{handle} | Society6"
     Shows: art print shop
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def art_creative_intel(client: Client, seed: str) -> ModuleResult:
    """Art/creative intel: DeviantArt (real name!), ArtStation, Redbubble, Society6."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="art_creative_intel: no handle")

    findings: list[Finding] = []

    # 1. DeviantArt (real name!)
    try:
        da_resp = await client.get(
            "https://www.deviantart.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if da_resp.status_code == 200:
            html = da_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""
            # Pattern: "Full Name on DeviantArt"
            da_name_m = re.match(r'^(.+?)\s+on\s+DeviantArt', og_title, re.IGNORECASE)
            if da_name_m:
                da_name = da_name_m.group(1).strip()
            else:
                da_name = re.sub(r'\s*[-–|]\s*DeviantArt.*$', '', og_title, flags=re.IGNORECASE).strip()

            if da_name and da_name.lower() not in {handle.lower(), "deviantart", ""} and "deviantart" not in da_name.lower():
                findings.append(Finding(
                    kind="identity", source="art_creative_intel",
                    title="DeviantArt: @" + handle + " → " + da_name,
                    url="https://www.deviantart.com/" + handle,
                    snippet="DeviantArt: handle=" + handle + " name=" + da_name + " [art community]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "deviantart",
                          "value": handle, "real_name": da_name},
                ))
    except Exception:
        pass

    # 2. ArtStation (professional portfolio — real name!)
    try:
        as_resp = await client.get(
            "https://www.artstation.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if as_resp.status_code == 200:
            html2 = as_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            as_name = re.sub(r'\s*[-–|]\s*(?:Portfolio|ArtStation).*$', '', og_title2, flags=re.IGNORECASE).strip()

            if as_name and as_name.lower() not in {handle.lower(), "artstation", ""} and "artstation" not in as_name.lower():
                findings.append(Finding(
                    kind="identity", source="art_creative_intel",
                    title="ArtStation: @" + handle + " → " + as_name,
                    url="https://www.artstation.com/" + handle,
                    snippet="ArtStation: handle=" + handle + " name=" + as_name + " [professional art portfolio]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "artstation",
                          "value": handle, "real_name": as_name},
                ))
    except Exception:
        pass

    # 3. Redbubble artist store
    try:
        rb_resp = await client.get(
            "https://www.redbubble.com/people/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if rb_resp.status_code == 200:
            html3 = rb_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            rb_name = re.sub(r"'s\s+Art\s*[-–|]\s*Redbubble.*$", '', og_title3, flags=re.IGNORECASE).strip()
            rb_name = re.sub(r'\s*[-–|]\s*Redbubble.*$', '', rb_name, flags=re.IGNORECASE).strip()

            if rb_name and rb_name.lower() not in {handle.lower(), "redbubble", ""} and "redbubble" not in rb_name.lower():
                findings.append(Finding(
                    kind="identity", source="art_creative_intel",
                    title="Redbubble: @" + handle + " → " + rb_name,
                    url="https://www.redbubble.com/people/" + handle,
                    snippet="Redbubble: handle=" + handle + " name=" + rb_name + " [art print shop]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "redbubble",
                          "value": handle, "real_name": rb_name},
                ))
    except Exception:
        pass

    # 4. Society6 art store
    try:
        s6_resp = await client.get(
            "https://society6.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if s6_resp.status_code == 200:
            html4 = s6_resp.text
            og_title_m4 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html4, re.IGNORECASE)
            og_title4 = og_title_m4.group(1).strip() if og_title_m4 else ""
            s6_name = re.sub(r"'s\s+Art.*$", '', og_title4, flags=re.IGNORECASE).strip()
            s6_name = re.sub(r'\s*[-–|]\s*Society6.*$', '', s6_name, flags=re.IGNORECASE).strip()

            if s6_name and s6_name.lower() not in {handle.lower(), "society6", ""} and "society6" not in s6_name.lower():
                findings.append(Finding(
                    kind="identity", source="art_creative_intel",
                    title="Society6: @" + handle + " → " + s6_name,
                    url="https://society6.com/" + handle,
                    snippet="Society6: handle=" + handle + " name=" + s6_name + " [art marketplace]",
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "society6",
                          "value": handle, "real_name": s6_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="art_creative_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
