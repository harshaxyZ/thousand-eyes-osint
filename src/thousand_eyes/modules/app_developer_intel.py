"""App developer and mobile platform intelligence.

App developers expose real identity through store listings and developer accounts.

Sources:
  1. Apple App Store (keyless! — iTunes Search API):
     GET https://itunes.apple.com/search?term={handle}&entity=software&limit=5
     Returns: { results: [{ trackName, artistName, sellerName, sellerUrl, ... }] }
     Real developer name + website!

  2. Google Play Store (keyless!):
     GET https://play.google.com/store/apps/developer?id={handle}
     og:title: "{Full Name} - Apps on Google Play" ← REAL NAME!
     Shows: apps published, reviews

  3. F-Droid (open source Android — keyless!):
     GET https://f-droid.org/packages/{package}
     But: requires package name, not handle

  4. Microsoft Store (keyless!):
     GET https://apps.microsoft.com/detail/{id}
     Requires app ID

  5. Amazon Appstore (keyless!):
     GET https://www.amazon.com/s?k={handle}&rh=n%3A2350149011
     Shows: developer name, apps

  6. Snap Kit (Snap developer — keyless!):
     GET https://kit.snapchat.com/portal/apps/{handle}
     Requires auth

  7. Chrome Web Store (keyless!):
     GET https://chrome.google.com/webstore/detail/{id}
     Requires extension ID
     GET https://chrome.google.com/webstore/search/{handle}
     og:title: "{Full Name} - Chrome Web Store" ← REAL NAME!

  8. Firefox Add-ons (keyless!):
     GET https://addons.mozilla.org/en-US/firefox/user/{handle}/
     og:title: "{Full Name} :: Firefox Add-ons User" ← REAL NAME!

  9. npm (keyless! — already in pypi_npm arm) — SKIP

  10. PyPI (keyless! — already in pypi_npm arm) — SKIP

  11. RubyGems (keyless! — already in software_registry_intel.py) — SKIP

  12. Crates.io (keyless! — already in software_registry_intel.py) — SKIP

  13. HuggingFace (keyless! — already in huggingface_deep arm) — SKIP

STRATEGY: iTunes App Store search (keyless! developer name + website!),
          Google Play developer page (real name!), Firefox Add-ons (real name!)
"""
from __future__ import annotations

import re
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult


async def app_developer_intel(client: Client, seed: str) -> ModuleResult:
    """App developer intel: iTunes App Store (developer name!), Google Play, Firefox Add-ons."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="app_developer_intel: no handle")

    findings: list[Finding] = []

    # 1. iTunes App Store search (keyless! — real developer name + website!)
    try:
        it_data: Any = await client.get_json(
            "https://itunes.apple.com/search",
            params={"term": handle, "entity": "software", "limit": "5"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if isinstance(it_data, dict) and it_data.get("results"):
            for result in (it_data.get("results") or [])[:3]:
                artist = result.get("artistName") or ""
                track = result.get("trackName") or ""
                seller_url = result.get("sellerUrl") or ""

                if artist and handle.lower() in artist.lower().replace(" ", "").replace("-", ""):
                    if artist.lower() != handle.lower():
                        emit = None
                        if seller_url:
                            dom_m = re.search(r'https?://([^/?#]+)', seller_url)
                            if dom_m:
                                emit = {"kind": "domain", "value": dom_m.group(1)}

                        findings.append(Finding(
                            kind="identity", source="app_developer_intel",
                            title="App Store: " + track + " by " + artist,
                            url=result.get("trackViewUrl") or "https://apps.apple.com",
                            snippet="App Store: app=" + track
                                    + " developer=" + artist
                                    + (" seller_url=" + seller_url[:30] if seller_url else ""),
                            evidence="api_check", tier=1,
                            data={"class": "identity", "platform": "app_store",
                                  "value": handle,
                                  "real_name": artist,
                                  "app": track,
                                  "seller_url": seller_url},
                            emit_lead=emit,
                        ))
                        break
    except Exception:
        pass

    # 2. Google Play developer page (real name!)
    try:
        gp_resp = await client.get(
            "https://play.google.com/store/apps/developer",
            params={"id": handle},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gp_resp.status_code == 200:
            html2 = gp_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_title2 = og_title_m2.group(1).strip() if og_title_m2 else ""
            gp_name = re.sub(r'\s*[-–]\s*Apps on Google Play.*$', '', og_title2, flags=re.IGNORECASE).strip()

            if gp_name and gp_name.lower() != handle.lower() and "google" not in gp_name.lower():
                findings.append(Finding(
                    kind="identity", source="app_developer_intel",
                    title="Google Play: developer " + handle + " → " + gp_name,
                    url="https://play.google.com/store/apps/developer?id=" + handle,
                    snippet="Google Play: developer=" + handle + " name=" + gp_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "google_play",
                          "value": handle,
                          "real_name": gp_name},
                ))
    except Exception:
        pass

    # 3. Firefox Add-ons (real name!)
    try:
        ff_resp = await client.get(
            "https://addons.mozilla.org/en-US/firefox/user/" + handle + "/",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ff_resp.status_code == 200:
            html3 = ff_resp.text
            og_title_m3 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html3, re.IGNORECASE)
            og_title3 = og_title_m3.group(1).strip() if og_title_m3 else ""
            ff_name = re.sub(r'\s*::\s*Firefox Add-ons.*$', '', og_title3, flags=re.IGNORECASE).strip()

            if ff_name and ff_name.lower() != handle.lower() and "firefox" not in ff_name.lower():
                findings.append(Finding(
                    kind="identity", source="app_developer_intel",
                    title="Firefox Add-ons: @" + handle + " → " + ff_name,
                    url="https://addons.mozilla.org/en-US/firefox/user/" + handle + "/",
                    snippet="Firefox Add-ons: handle=" + handle + " name=" + ff_name,
                    evidence="page_check", tier=1,
                    data={"class": "identity", "platform": "firefox_addons",
                          "value": handle,
                          "real_name": ff_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="app_developer_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
