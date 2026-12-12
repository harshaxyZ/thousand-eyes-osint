"""Pinterest deep intelligence — board analysis, real name, and profile data.

Pinterest has 400M+ monthly users. Public profiles are searchable.

Sources:
  1. Pinterest profile page (keyless!):
     GET https://www.pinterest.com/{handle}/
     og:title: "{Full Name} | Pinterest" ← REAL NAME!
     og:description: bio or follower count
     JSON+LD: author with name, url, image

  2. Pinterest API v3 (keyless!):
     GET https://www.pinterest.com/resource/UserResource/get/?source_url=/{handle}/&data={"options":{"username":"{handle}"}}
     Returns: JSON with full user data:
     {
       "resource_response": {
         "data": {
           "full_name": "Full Name",
           "follower_count": N,
           "following_count": N,
           "pin_count": N,
           "board_count": N,
           "about": "bio...",
           "location": "City, Country",
           "website_url": "https://...",
           "indexed": true/false
         }
       }
     }
     This is THE richest Pinterest endpoint! Real name + location + website!

  3. Pinterest board names:
     GET https://www.pinterest.com/{handle}/_ngapi/boards/
     Returns: board names, descriptions (reveals interests!)

  4. Pinstagram / Pinterest analytics (keyless!):
     Not easily accessible

  5. Pinterest URL with invite code:
     GET https://in.pinterest.com/{handle}/?invite_code=...
     Returns same profile data, invite code is ignored for read access

STRATEGY: Pinterest API v3 resource endpoint gives: full_name + location + website + follower count!
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def pinterest_deep_intel(client: Client, seed: str) -> ModuleResult:
    """Pinterest deep intel: v3 API (REAL NAME + location + website + followers!), og:title."""
    seed_clean = seed.strip().rstrip("/")
    # Support full Pinterest URLs: https://in.pinterest.com/mxcckie/
    if "pinterest.com/" in seed_clean:
        m = re.search(r'pinterest\.com/([^/?#]+)', seed_clean)
        handle = m.group(1) if m else seed_clean
    else:
        handle = seed_clean.lstrip("@")

    if not handle:
        return ModuleResult(skipped="pinterest_deep_intel: no handle")

    findings: list[Finding] = []

    # 1. Pinterest API v3 (REAL NAME + location + website!)
    try:
        api_resp = await client.get_json(
            "https://www.pinterest.com/resource/UserResource/get/",
            params={
                "source_url": "/" + handle + "/",
                "data": '{"options":{"username":"' + handle + '"},"context":{}}',
            },
            headers={"User-Agent": "Mozilla/5.0",
                     "X-Requested-With": "XMLHttpRequest",
                     "Accept": "application/json"},
        )
        if isinstance(api_resp, dict):
            resp_data = (api_resp.get("resource_response") or {}).get("data") or {}
            if resp_data:
                full_name = resp_data.get("full_name") or ""
                location = resp_data.get("location") or ""
                website = resp_data.get("website_url") or ""
                bio = resp_data.get("about") or ""
                followers = resp_data.get("follower_count") or 0
                following = resp_data.get("following_count") or 0
                pins = resp_data.get("pin_count") or 0

                if full_name:
                    emit = None
                    if website:
                        emit = {"kind": "domain", "value": re.sub(r'https?://', '', website).rstrip("/")}

                    findings.append(Finding(
                        kind="identity", source="pinterest_deep_intel",
                        title="Pinterest: @" + handle + " → " + full_name
                              + (" (" + location + ")" if location else "")
                              + (" " + str(followers) + " followers" if followers else ""),
                        url="https://www.pinterest.com/" + handle + "/",
                        snippet="Pinterest v3: handle=" + handle
                                + " name=" + full_name
                                + (" location=" + location if location else "")
                                + (" website=" + website[:30] if website else "")
                                + (" followers=" + str(followers) if followers else "")
                                + (" pins=" + str(pins) if pins else "")
                                + (" bio=" + bio[:30] if bio else ""),
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "pinterest",
                              "value": handle,
                              "real_name": full_name,
                              "location": location,
                              "website": website},
                        emit_lead=emit,
                    ))
    except Exception:
        pass

    # 2. Pinterest og:title fallback (real name!)
    if not findings:
        try:
            pin_resp = await client.get(
                "https://www.pinterest.com/" + handle + "/",
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if pin_resp.status_code == 200:
                html = pin_resp.text
                og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
                og_title = og_title_m.group(1).strip() if og_title_m else ""

                # "Full Name | Pinterest" or "Full Name (handle) | Pinterest"
                pin_name = re.sub(r'\s*\([^)]+\)\s*\|?\s*Pinterest$', '', og_title).strip()
                pin_name = re.sub(r'\s*\|?\s*Pinterest$', '', pin_name).strip()

                if pin_name and pin_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="pinterest_deep_intel",
                        title="Pinterest: @" + handle + " → " + pin_name,
                        url="https://www.pinterest.com/" + handle + "/",
                        snippet="Pinterest og: handle=" + handle + " name=" + pin_name,
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "pinterest",
                              "value": handle,
                              "real_name": pin_name},
                    ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="pinterest_deep_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
