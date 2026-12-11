"""Google Scholar profile OSINT — academic identity.

Google Scholar has public author profiles with:
  - Real name (required)
  - Affiliation (university/research institute)
  - Research interests (keywords)
  - h-index, citation count, i10-index
  - Co-authors (network graph)
  - Homepage URL (personal academic page, often with email)

Combined with Semantic Scholar (academic_search.py), this gives
comprehensive academic identity coverage.

NOTE: Google Scholar blocks scrapers. We use the Scholarly library or
direct HTML parsing with realistic headers. Fallback to serp-based search.
"""
from __future__ import annotations

import re
import urllib.parse

from ..http import Client, describe
from ..models import Finding, ModuleResult


async def google_scholar(client: Client, seed: str) -> ModuleResult:
    """Google Scholar author profile OSINT."""
    name_or_handle = seed.strip()
    if not name_or_handle:
        return ModuleResult(skipped="google_scholar: no input")

    findings: list[Finding] = []

    # 1. Search for author profile
    try:
        # Google Scholar author search
        search_resp = await client.get(
            "https://scholar.google.com/scholar",
            params={
                "q": "author:" + name_or_handle,
                "hl": "en",
                "as_sdt": "0,5",
            },
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9",
            },
            timeout=6.0,
            follow_redirects=True,
        )
        if search_resp.status_code == 200:
            html = search_resp.text

            # Extract author profile links
            profile_ms = re.findall(
                r'/citations\?(?:user=([A-Za-z0-9_-]+)[^"]*|[^"]*user=([A-Za-z0-9_-]+))',
                html
            )
            if profile_ms:
                user_id = (profile_ms[0][0] or profile_ms[0][1] or "").strip()
                if user_id:
                    # Fetch author profile page
                    prof_resp = await client.get(
                        "https://scholar.google.com/citations",
                        params={"user": user_id, "hl": "en"},
                        headers={
                            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                                          "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36",
                        },
                        timeout=6.0,
                        follow_redirects=True,
                    )
                    if prof_resp.status_code == 200:
                        prof_html = prof_resp.text
                        prof_url = "https://scholar.google.com/citations?user=" + user_id

                        # Name
                        name_m = re.search(r'id="gsc_prf_in"[^>]*>([^<]{2,80})</div>', prof_html)
                        # Affiliation
                        aff_m = re.search(r'class="gsc_prf_il"[^>]*>([^<]{2,100})<', prof_html)
                        # Homepage
                        url_m = re.search(r'href="([^"]{5,200})"[^>]*class="gsc_prf_ila"', prof_html)
                        # Interests
                        interests = re.findall(r'class="gs_ibl gsc_prf_ila"[^>]*>([^<]{1,50})<', prof_html)
                        # Citation stats
                        stats_ms = re.findall(r'class="gsc_rsb_std">(\d+)</td>', prof_html)

                        if name_m:
                            name = name_m.group(1).strip()
                            findings.append(Finding(
                                kind="account", source="google_scholar",
                                title="Google Scholar: " + name,
                                url=prof_url,
                                snippet="Scholar profile=" + name,
                                evidence="profile_page", tier=2,
                                data={"class": "account", "platform": "google_scholar"},
                            ))
                            if name.lower() != name_or_handle.lower():
                                findings.append(Finding(
                                    kind="identity", source="google_scholar",
                                    title="Scholar name: " + name,
                                    url=prof_url,
                                    snippet="Google Scholar full name=" + name,
                                    evidence="profile_page", tier=1,
                                    data={"class": "name", "value": name},
                                ))

                        if aff_m:
                            affiliation = aff_m.group(1).strip()
                            findings.append(Finding(
                                kind="identity", source="google_scholar",
                                title="Scholar affiliation: " + affiliation[:60],
                                url=prof_url,
                                snippet="affiliation=" + affiliation,
                                evidence="profile_page", tier=1,
                                data={"class": "employer", "value": affiliation},
                            ))

                        if url_m:
                            homepage = url_m.group(1)
                            findings.append(Finding(
                                kind="signal", source="google_scholar",
                                title="Scholar homepage: " + homepage[:60],
                                url=homepage,
                                snippet="homepage=" + homepage,
                                evidence="profile_page", tier=2,
                                data={"class": "webmention", "value": homepage},
                                emit_lead={"kind": "url", "value": homepage},
                            ))

                        for interest in interests[:5]:
                            findings.append(Finding(
                                kind="signal", source="google_scholar",
                                title="Scholar interest: " + interest,
                                url=prof_url,
                                snippet="Research interest: " + interest,
                                evidence="profile_page", tier=2,
                                data={"class": "metric", "value": interest,
                                      "field": "tech_stack"},
                            ))

                        if len(stats_ms) >= 2:
                            cites = stats_ms[0]
                            h_idx = stats_ms[2] if len(stats_ms) > 2 else ""
                            if cites:
                                findings.append(Finding(
                                    kind="signal", source="google_scholar",
                                    title="Scholar citations: " + cites
                                          + ((" h-index=" + h_idx) if h_idx else ""),
                                    url=prof_url,
                                    snippet="citations=" + cites,
                                    evidence="profile_page", tier=2,
                                    data={"class": "metric",
                                          "value": cites + " citations",
                                          "field": "history"},
                                ))
    except Exception as exc:
        return ModuleResult(error="google_scholar: " + describe(exc))

    if not findings:
        return ModuleResult(error="google_scholar: not found on Google Scholar")
    return ModuleResult(findings=findings)
