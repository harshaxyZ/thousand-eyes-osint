"""App Store / Google Play author OSINT — find apps published under a name/email.

App store developer accounts expose:
  - Developer real name (Apple requires legal name)
  - Developer website URL
  - Support email
  - Privacy policy URL (may contain company name and address)
  - Published apps → description → tech stack / interests

Apple App Store:
  - itunes.apple.com/search?term={name}&entity=software (iTunes Search API)
  - Keyless, returns developer name and app info

Google Play:
  - play.google.com/store/developer?id={name} (HTML scrape)
  - play.google.com/store/search?q={name}&c=apps (HTML)
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def appstore_lookup(client: Client, seed: str) -> ModuleResult:
    """Find app developer profiles on Apple App Store and Google Play."""
    seed = seed.strip()
    # Accept email or name
    is_email = "@" in seed
    if is_email:
        # Use the part before @ as developer name
        query = seed.split("@")[0]
    else:
        query = seed.lstrip("@")

    if not query:
        return ModuleResult(skipped="appstore_lookup: no query")

    findings: list[Finding] = []

    # 1. Apple iTunes Search API — search for apps by developer name
    try:
        itunes_data = await client.get_json(
            "https://itunes.apple.com/search",
            params={"term": query, "entity": "software", "limit": "5",
                    "country": "us"},
            timeout=6.0,
        )
        results = (itunes_data or {}).get("results") or []
        developers_seen: set[str] = set()

        for app in results[:5]:
            dev_name = app.get("artistName") or app.get("sellerName") or ""
            dev_id = app.get("artistId") or ""
            dev_url = app.get("sellerUrl") or ""
            app_name = app.get("trackName") or ""
            app_url = app.get("trackViewUrl") or ""
            genre = app.get("primaryGenreName") or ""

            if not dev_name:
                continue

            dev_key = str(dev_id) or dev_name.lower()
            if dev_key not in developers_seen:
                developers_seen.add(dev_key)
                dev_page = "https://apps.apple.com/us/developer/" + dev_name.replace(" ", "-") + "/id" + str(dev_id)

                findings.append(Finding(
                    kind="account", source="appstore_lookup",
                    title="App Store developer: " + dev_name,
                    url=dev_page,
                    snippet="Apple developer: " + dev_name + " (apps include: " + app_name + ")",
                    evidence="profile_page", tier=2,
                    data={"class": "account", "platform": "app_store",
                          "constellation": ["ios", "apple"]},
                ))

                # Developer website → massive pivot
                if dev_url and dev_url.startswith("http"):
                    findings.append(Finding(
                        kind="signal", source="appstore_lookup",
                        title="App Store developer website: " + dev_url[:60],
                        url=dev_url,
                        snippet="Developer website: " + dev_url,
                        evidence="profile_page", tier=2,
                        data={"class": "webmention", "value": dev_url},
                    ))

            if app_name and app_url:
                findings.append(Finding(
                    kind="signal", source="appstore_lookup",
                    title="App: " + app_name + " (" + genre + ")",
                    url=app_url,
                    snippet="App on App Store: " + app_name + " genre=" + genre,
                    evidence="profile_page", tier=3,
                    data={"class": "exposure", "value": app_name, "field": "tech_stack"},
                ))
    except Exception:
        pass

    # 2. Google Play developer search (HTML)
    try:
        resp = await client.get(
            "https://play.google.com/store/search",
            params={"q": query, "c": "apps"},
            headers={"Accept-Language": "en-US,en;q=0.9"},
            timeout=6.0,
        )
        if resp.status_code == 200:
            text = resp.text
            # Extract app names and developers from search results
            app_names = re.findall(r'"name":"([^"]{3,60})"', text)
            dev_names = re.findall(r'"author":\s*\{"name":"([^"]{2,50})"', text)

            if app_names or dev_names:
                matching_devs = [d for d in dev_names[:5] if query.lower() in d.lower()]
                if matching_devs:
                    dev = matching_devs[0]
                    findings.append(Finding(
                        kind="account", source="appstore_lookup",
                        title="Google Play developer: " + dev,
                        url="https://play.google.com/store/developer?id=" + dev.replace(" ", "+"),
                        snippet="Google Play developer found: " + dev,
                        evidence="profile_page", tier=2,
                        data={"class": "account", "platform": "google_play",
                              "constellation": ["android", "google"]},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="appstore_lookup: no apps found for " + query[:40])
    return ModuleResult(findings=findings)
