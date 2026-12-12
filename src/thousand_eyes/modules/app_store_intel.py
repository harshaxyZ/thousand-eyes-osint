from __future__ import annotations
import re
from ..http import Client
from ..models import Finding, ModuleResult


async def app_store_intel(client: Client, seed: str) -> ModuleResult:
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="app_store_intel: no handle")
    findings: list[Finding] = []

    # Google Play Store — developer lookup
    try:
        gp_resp = await client.get(
            f"https://play.google.com/store/apps/developer?id={handle}",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if gp_resp.status_code == 200:
            html = gp_resp.text
            m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            if m:
                name = re.sub(r'\s*[-–|]\s*(Google Play|Android).*$', '', m.group(1), flags=re.IGNORECASE).strip()
                if name and len(name) > 2 and "google" not in name.lower():
                    findings.append(Finding(
                        kind="identity", source="app_store_intel",
                        title=f"Google Play Developer: {handle} → {name}",
                        url=f"https://play.google.com/store/apps/developer?id={handle}",
                        snippet=f"Google Play developer: name={name}",
                        evidence="page_check", tier=1,
                        data={"class": "identity", "platform": "google_play", "value": handle, "real_name": name},
                    ))
    except Exception:
        pass

    # Apple App Store — search for developer
    try:
        as_resp = await client.get(
            f"https://itunes.apple.com/search?term={handle}&entity=software&media=software&limit=1",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"},
        )
        if as_resp.status_code == 200:
            as_data = as_resp.json()
            results = as_data.get("results", [])
            if results:
                artist_name = results[0].get("artistName", "")
                if artist_name and artist_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="app_store_intel",
                        title=f"App Store: {handle} developer → {artist_name}",
                        url=f"https://apps.apple.com/us/developer/{handle}",
                        snippet=f"App Store developer: name={artist_name}",
                        evidence="api_keyed", tier=1,
                        data={"class": "identity", "platform": "app_store", "value": handle, "real_name": artist_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error=f"app_store_intel: no data for @{handle}")
    return ModuleResult(findings=findings)
