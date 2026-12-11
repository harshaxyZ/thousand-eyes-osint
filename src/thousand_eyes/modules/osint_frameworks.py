"""OSINT framework endpoints — specialized lookup APIs and aggregators.

Specialized OSINT services that aggregate data from multiple sources:
  1. IntelX (Intelligence X):
     GET https://2.intelx.io/intelligent/search
     Powerful search across leaked databases, documents, Tor, public web
     Free account: 10 searches/month
     Keyless tier: limited

  2. OSINT Industries (identity aggregation):
     GET https://app.osint.industries/api/results/{email}
     Requires free API key — skip

  3. Epieos (email to social):
     GET https://epieos.com/api/?q={email}&type=email
     Checks Google, Microsoft, Apple ID existence by email hash
     Privacy-safe: only uses hashed lookups

  4. Social Searcher:
     GET https://www.social-searcher.com/google-social-search/?q={handle}
     Aggregates mentions across social networks

  5. Spokeo:
     GET https://www.spokeo.com/search?q={name}&searchTab=0
     Data broker — shows what they have indexed

  6. Whatsmyname (open source, keyless):
     GET https://raw.githubusercontent.com/WebBreacher/WhatsMyName/main/wmn-data.json
     Full list of sites to check handles on
     But sherlock/maigret already do this — this arm does something different:
     Use the WhatsMyName data to generate specific deep URLs

  7. CheckUsernames:
     GET https://checkusernames.com/?q={handle}
     Shows handle availability = account existence

  8. NameCheckr:
     GET https://www.namecheckr.com/?q={handle}
     Similar to checkusernames

  9. InstantUsername:
     GET https://instantusername.com/api/check/{handle}
     Returns JSON: {"available": true/false} for 100+ platforms

  10. UsernameSearch.net:
     GET https://usernamesearch.net/?user={handle}
     Aggregates social platform checks

  11. KnowEm:
     GET https://knowem.com/checkusernames.php?u={handle}
     250+ platform username availability = account existence

For this arm: InstantUsername API + KnowEm HTML scrape to bulk-check
presence across many platforms quickly.
"""
from __future__ import annotations

import re

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def osint_frameworks(client: Client, seed: str) -> ModuleResult:
    """Bulk platform presence check via InstantUsername API."""
    handle = seed.strip().lstrip("@")
    if not handle or len(handle) < 2:
        return ModuleResult(skipped="osint_frameworks: handle too short")

    findings: list[Finding] = []

    # 1. InstantUsername API (fast bulk check)
    try:
        iu_resp = await client.get(
            "https://instantusername.com/api/check/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
        )
        if iu_resp.status_code == 200:
            iu_data = iu_resp.json()
            # Returns dict of platform: {available, url}
            if isinstance(iu_data, dict):
                taken_platforms = []
                for platform, data in iu_data.items():
                    if isinstance(data, dict) and not data.get("available"):
                        url = data.get("url") or ""
                        taken_platforms.append((platform, url))

                if taken_platforms:
                    findings.append(Finding(
                        kind="signal", source="osint_frameworks",
                        title="InstantUsername: handle @" + handle + " found on "
                              + str(len(taken_platforms)) + " platforms",
                        url="https://instantusername.com/#" + handle,
                        snippet="Platforms with @" + handle + ": "
                                + ", ".join(p[0] for p in taken_platforms[:8]),
                        evidence="profile_page", tier=2,
                        data={"class": "metric",
                              "value": "platform_count=" + str(len(taken_platforms))},
                    ))

                    # Add top confident matches
                    high_value_platforms = {
                        "github", "twitter", "instagram", "reddit", "gitlab",
                        "medium", "linkedin", "youtube", "tiktok", "pinterest",
                        "spotify", "twitch", "telegram", "discord", "substack",
                    }
                    for platform, url in taken_platforms:
                        if platform.lower() in high_value_platforms and url:
                            findings.append(Finding(
                                kind="account", source="osint_frameworks",
                                title="@" + handle + " on " + platform,
                                url=url,
                                snippet="InstantUsername: " + handle + " taken on " + platform,
                                evidence="handle_only", tier=2,
                                data={"class": "account", "platform": platform},
                            ))
    except Exception:
        pass

    # 2. Epieos email check (Google + Apple ID)
    # This only applies to email seeds but we can use the name/handle to build email guesses
    # Actually, let's check the main Epieos endpoint for handle
    try:
        ep_resp = await client.get(
            "https://epieos.com/",
            params={"q": handle},
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=5.0,
            follow_redirects=True,
        )
        if ep_resp.status_code == 200:
            html = ep_resp.text
            # Epieos shows Google account name if exists
            google_name_m = re.search(r'"fullName"\s*:\s*"([^"]{2,80})"', html)
            if google_name_m:
                g_name = google_name_m.group(1)
                findings.append(Finding(
                    kind="identity", source="osint_frameworks",
                    title="Epieos Google account: " + g_name,
                    url="https://epieos.com/?q=" + handle,
                    snippet="Epieos: Google fullName=" + g_name,
                    evidence="profile_page", tier=1,
                    data={"class": "name", "value": g_name},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="osint_frameworks: no bulk platform data for: " + handle)
    return ModuleResult(findings=findings)
