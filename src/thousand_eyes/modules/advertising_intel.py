"""Advertising intelligence — AdTech trackers, app publisher data, ad accounts.

Advertising and marketing platforms expose identity data:

  1. Meta Ad Library (keyless!):
     GET https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=ALL&q={name}
     Returns: advertiser names, page names (can link to person)

  2. Google Ads Transparency Center (keyless!):
     GET https://adstransparency.google.com/advertiser/{id}
     Not easily enumerable without advertiser ID

  3. App Store / Google Play publisher lookup:
     App Store:
     GET https://itunes.apple.com/search?term={handle}&entity=software&media=software
     Returns: developer name, seller name, support URL, website URL!
     → REAL NAME and COMPANY from app development!

     Google Play (keyless scraping):
     GET https://play.google.com/store/apps/developer?id={handle}
     Returns: developer's app list

  4. Chrome Extension publisher:
     GET https://chrome.google.com/webstore/search/{handle}
     Developer information in extension listings

  5. Shodan (IoT/device search):
     GET https://shodan.io/host/{ip}
     Requires API key for most features

  6. Censys (certificate search, partial keyless):
     GET https://search.censys.io/search?resource=hosts&q=domain:{domain}

  7. PublicWWW (source code search):
     GET https://publicwww.com/websites/"{handle}"/
     Finds websites containing the handle in source code!
     Keyless basic results

  8. SpyFu (competitor SEO, partial keyless):
     GET https://www.spyfu.com/domain/overview?query={domain}

  9. SemRush (domain analytics):
     Requires auth

  10. BuiltWith (tech stack):
      GET https://builtwith.com/{domain}
      Returns: technologies used (can reveal analytics IDs like GA tracking ID!)
      A Google Analytics ID shared between multiple sites → find all sites!

  11. Analytics ID cross-matching:
      If we find UA-XXXXXX-X from one site, search for it in PublicWWW
      to find other sites owned by the same person!

  12. iOS App Store publisher search:
      GET https://itunes.apple.com/search?term={name}&entity=software
      Returns: developer info with website URL and email (sometimes!)

STRATEGY: App Store iOS publisher (real name + website!), Chrome Extension, PublicWWW
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from ..http import Client
from ..models import Finding, ModuleResult


async def advertising_intel(client: Client, seed: str) -> ModuleResult:
    """Advertising intel: iOS App Store publisher (real name!), Chrome extension lookup."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="advertising_intel: no handle")

    findings: list[Finding] = []

    # 1. iOS App Store — developer/publisher search
    try:
        appstore_data = await client.get_json(
            "https://itunes.apple.com/search?term=" + quote_plus(handle)
            + "&entity=software&media=software&limit=5",
        )
        if isinstance(appstore_data, dict):
            results = appstore_data.get("results") or []
            seen_devs: set[str] = set()

            for app in results[:3]:
                dev_name = app.get("artistName") or app.get("sellerName") or ""
                dev_id = app.get("artistId") or ""
                app_name = app.get("trackName") or ""
                seller_url = app.get("sellerUrl") or ""
                support_url = app.get("supportUrl") or ""

                if dev_name and dev_name not in seen_devs:
                    seen_devs.add(dev_name)
                    findings.append(Finding(
                        kind="signal", source="advertising_intel",
                        title="iOS App developer: " + dev_name + " (app: " + app_name + ")",
                        url="https://apps.apple.com/developer/id" + str(dev_id),
                        snippet="App Store: developer=" + dev_name + " app=" + app_name
                                + (" url=" + seller_url[:40] if seller_url else ""),
                        evidence="api_check", tier=1,
                        data={"class": "affiliation",
                              "value": "ios_developer=" + dev_name
                                       + (" developer_id=" + str(dev_id) if dev_id else "")},
                    ))

                    if seller_url:
                        dom_m = re.search(r'https?://([^/]+)', seller_url)
                        if dom_m:
                            findings.append(Finding(
                                kind="signal", source="advertising_intel",
                                title="iOS App developer website: " + dom_m.group(1),
                                url=seller_url,
                                snippet="App Store: developer_site=" + seller_url[:60],
                                evidence="api_check", tier=1,
                                data={"class": "domain", "value": dom_m.group(1)},
                                emit_lead={"kind": "domain", "value": dom_m.group(1)},
                            ))
    except Exception:
        pass

    # 2. Google Play developer page
    try:
        gplay_resp = await client.get(
            "https://play.google.com/store/apps/developer?id=" + quote_plus(handle),
            headers={
                "User-Agent": "Mozilla/5.0",
                "Accept-Language": "en-US,en;q=0.9",
            },
        )
        if gplay_resp.status_code == 200:
            html = gplay_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_title = og_title_m.group(1).strip() if og_title_m else ""

            if og_title and handle.lower() in html.lower() and len(html) > 2000:
                findings.append(Finding(
                    kind="signal", source="advertising_intel",
                    title="Google Play developer: " + og_title[:60],
                    url="https://play.google.com/store/apps/developer?id=" + quote_plus(handle),
                    snippet="Google Play: developer=" + handle,
                    evidence="profile_page", tier=1,
                    data={"class": "affiliation", "value": "android_developer=" + handle},
                ))

                # Try to find email (sometimes in contact info)
                email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', html)
                if email_m:
                    email = email_m.group(0).lower()
                    if "noreply" not in email and "google" not in email and "android" not in email:
                        findings.append(Finding(
                            kind="identity", source="advertising_intel",
                            title="Google Play dev email: " + email,
                            url="https://play.google.com/store/apps/developer?id=" + quote_plus(handle),
                            snippet="Google Play contact: " + email,
                            evidence="profile_page", tier=1,
                            data={"class": "email", "value": email},
                            emit_lead={"kind": "email", "value": email},
                        ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="advertising_intel: no app/developer data for: " + handle)
    return ModuleResult(findings=findings)
