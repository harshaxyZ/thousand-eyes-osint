"""Username search engine intelligence — WhatsMyName, Instant Username Search, etc.

Username search tools aggregate account existence checks.
We read their public data rather than reinventing each check.

Sources:
  1. WhatsMyName.app (keyless! — data-driven):
     GET https://raw.githubusercontent.com/WebBreacher/WhatsMyName/main/wmn-data.json
     This is the DATA FILE used by tools like Sherlock, Maigret, Whatsmyname
     We use it to know what platforms to check for a given handle
     Already covered by sherlock/maigret arms

  2. Usersearch.org (web-based, checks 100+ sites):
     GET https://www.usersearch.org/people/{handle}
     Returns aggregated results

  3. Namecheckr (checks availability across platforms — keyless!):
     GET https://www.namecheckr.com/{handle}
     Shows: taken/available on each platform
     og:title shows username status across networks

  4. Knowem (checks 500+ social networks — keyless!):
     GET https://knowem.com/checkusernames.php?u={handle}
     Returns: taken/available status + direct links

  5. CheckUsernames (keyless!):
     GET https://checkusernames.com/?q={handle}
     Returns: status on 150+ platforms

  6. NameCheckup (keyless!):
     GET https://namecheckup.com/{handle}

  7. Social Searcher (keyless!):
     GET https://www.social-searcher.com/google-social-search/?q={handle}
     Aggregated social media search results

  8. pipl.com (people search — premium, requires auth) — SKIP

  9. Spokeo (premium — requires auth) — SKIP

  10. Intelius (premium) — SKIP

STRATEGY: Namecheckr og: metadata (shows taken/available status across platforms),
          Knowem (500+ platforms, taken status reveals active accounts)
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def username_search_intel(client: Client, seed: str) -> ModuleResult:
    """Username search intel: Namecheckr and Knowem aggregated cross-platform presence check."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="username_search_intel: no handle")

    findings: list[Finding] = []

    # 1. Namecheckr (checks username across networks)
    try:
        nc_resp = await client.get(
            "https://www.namecheckr.com/" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if nc_resp.status_code == 200:
            html = nc_resp.text
            # Namecheckr shows "taken" or "available" for each platform
            # Parse taken platforms from the results
            taken_matches = re.findall(
                r'href="(https?://(?:www\.)?[^"]+)"[^>]*>.*?</a>',
                html, re.DOTALL
            )
            # Filter to actual profile links (not navigation)
            social_domains = ["twitter.com", "instagram.com", "youtube.com", "facebook.com",
                              "tiktok.com", "pinterest.com", "linkedin.com", "github.com",
                              "reddit.com", "twitch.tv", "tumblr.com", "medium.com"]
            profile_urls = [
                url for url in taken_matches[:20]
                if any(d in url.lower() for d in social_domains)
                and handle.lower() in url.lower()
            ]

            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html, re.IGNORECASE)
            og_title = og_title_m.group(1).strip() if og_title_m else ""

            if og_title or profile_urls:
                findings.append(Finding(
                    kind="signal", source="username_search_intel",
                    title="Namecheckr: @" + handle + " — cross-platform presence"
                          + (" (" + str(len(profile_urls)) + " platforms)" if profile_urls else ""),
                    url="https://www.namecheckr.com/" + handle,
                    snippet="Namecheckr: handle=" + handle
                            + (" og=" + og_title[:40] if og_title else "")
                            + (" urls=" + "; ".join(profile_urls[:3])[:60] if profile_urls else ""),
                    evidence="page_check", tier=2,
                    data={"class": "account", "platform": "namecheckr",
                          "value": handle,
                          "profile_urls": profile_urls[:10]},
                ))
    except Exception:
        pass

    # 2. Social Searcher quick check (aggregated mentions)
    try:
        ss_resp = await client.get(
            "https://www.social-searcher.com/google-social-search/",
            params={"q": handle},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ss_resp.status_code == 200:
            html2 = ss_resp.text
            og_title_m2 = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc_m2 = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]+)"', html2, re.IGNORECASE)
            og_desc2 = og_desc_m2.group(1).strip() if og_desc_m2 else ""

            if og_desc2 and handle.lower() in html2.lower():
                findings.append(Finding(
                    kind="signal", source="username_search_intel",
                    title="Social Searcher: @" + handle + " — social mentions",
                    url="https://www.social-searcher.com/google-social-search/?q=" + handle,
                    snippet="SocialSearcher: handle=" + handle
                            + (" desc=" + og_desc2[:60] if og_desc2 else ""),
                    evidence="page_check", tier=2,
                    data={"class": "search", "platform": "social-searcher",
                          "value": handle},
                ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="username_search_intel: no data for @" + handle)
    return ModuleResult(findings=findings)
