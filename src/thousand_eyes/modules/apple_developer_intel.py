"""Apple developer intelligence — App Store, TestFlight, Apple Developer.

App Store developers expose real identity data:
  1. App Store app lookup (completely keyless!):
     GET https://itunes.apple.com/lookup?bundleId={bundleId}
     GET https://itunes.apple.com/search?term={handle}&entity=software&limit=5
     Returns: trackName, sellerName, sellerUrl, artistId, artistName
     sellerName = real company or developer name!
     sellerUrl = developer website (emit_lead!)

  2. Developer apps list:
     GET https://itunes.apple.com/lookup?id={artistId}&entity=software
     Returns: all apps by this developer

  3. App Store developer page:
     GET https://apps.apple.com/developer/id{artistId}
     og:title: "{Developer Name} - Apps on the App Store"

  4. TestFlight beta apps:
     GET https://testflight.apple.com/join/{beta_code}
     Shows: developer name, app name

  5. Privacy Nutrition Labels:
     Apple requires detailed privacy labels since iOS 14
     Contains data types collected by apps

  6. Apple Developer Forums:
     GET https://developer.apple.com/forums/profile/{handle}
     Requires login — skip

  7. macOS app codesign identity:
     Apps signed with Apple Developer ID contain:
     "Developer ID Application: {Name} ({TeamID})"
     - Name = real legal name or company name!
     - TeamID = Apple Team ID (can pivot to other apps)

  8. Bundle ID pattern:
     com.{companyname}.{appname} → reveals company name
     E.g.: com.facebook.Messenger, com.microsoft.Office

  9. Apple Maps Reviews:
     GET https://maps.apple.com/place?... (iOS only)
     Reviews are linked to Apple IDs

  10. App Store Review responses:
      Developer responses to reviews contain name/signature
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def apple_developer_intel(client: Client, seed: str) -> ModuleResult:
    """Apple developer intelligence: App Store seller name, website, apps."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="apple_developer_intel: no handle")

    findings: list[Finding] = []

    # 1. Search App Store for apps by this developer/handle
    try:
        search_data = await client.get_json(
            "https://itunes.apple.com/search",
            params={
                "term": handle,
                "entity": "software",
                "limit": "5",
                "country": "US",
            },
            timeout=5.0,
        )
        if isinstance(search_data, dict) and search_data.get("results"):
            results = search_data["results"]
            # Look for exact handle match in app name or seller name
            for app in results:
                seller = app.get("sellerName") or ""
                seller_url = app.get("sellerUrl") or ""
                artist_name = app.get("artistName") or ""
                app_name = app.get("trackName") or ""
                artist_id = app.get("artistId") or 0
                app_url = app.get("trackViewUrl") or ""

                # Only count if seller/artist name matches handle
                if handle.lower() in seller.lower() or handle.lower() in artist_name.lower():
                    findings.append(Finding(
                        kind="identity", source="apple_developer_intel",
                        title="App Store developer: " + (seller or artist_name),
                        url=app_url,
                        snippet="App: " + app_name + " seller=" + seller
                                + " artist=" + artist_name,
                        evidence="api_check", tier=1,
                        data={"class": "identity", "platform": "appstore",
                              "artist_id": str(artist_id)},
                    ))

                    if seller and seller.lower() != handle.lower():
                        findings.append(Finding(
                            kind="identity", source="apple_developer_intel",
                            title="App Store seller name: " + seller,
                            url=app_url,
                            snippet="Apple App Store: sellerName=" + seller,
                            evidence="api_check", tier=1,
                            data={"class": "name", "value": seller},
                        ))

                    if seller_url:
                        # Normalize URL
                        if not seller_url.startswith("http"):
                            seller_url = "https://" + seller_url
                        domain_m = re.search(r'https?://([^/]+)', seller_url)
                        if domain_m:
                            dev_domain = domain_m.group(1)
                            findings.append(Finding(
                                kind="signal", source="apple_developer_intel",
                                title="App Store developer website: " + seller_url,
                                url=seller_url,
                                snippet="Apple developer URL: " + seller_url,
                                evidence="api_check", tier=1,
                                data={"class": "domain", "value": dev_domain},
                                emit_lead={"kind": "domain", "value": dev_domain},
                            ))
                    break

    except Exception:
        pass

    # 2. Developer lookup by artist name (broader search)
    if not findings:
        try:
            dev_search = await client.get_json(
                "https://itunes.apple.com/search",
                params={
                    "term": handle,
                    "entity": "software",
                    "attribute": "authorTerm",
                    "limit": "3",
                },
                timeout=5.0,
            )
            if isinstance(dev_search, dict) and dev_search.get("results"):
                for app in dev_search["results"][:2]:
                    seller = app.get("sellerName") or ""
                    app_name = app.get("trackName") or ""
                    app_url = app.get("trackViewUrl") or ""

                    if seller:
                        findings.append(Finding(
                            kind="signal", source="apple_developer_intel",
                            title="App Store app: " + app_name + " by " + seller,
                            url=app_url,
                            snippet="App Store: appName=" + app_name + " seller=" + seller,
                            evidence="api_check", tier=2,
                            data={"class": "account", "platform": "appstore"},
                        ))
                        break
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="apple_developer_intel: no App Store data for: " + handle)
    return ModuleResult(findings=findings)
