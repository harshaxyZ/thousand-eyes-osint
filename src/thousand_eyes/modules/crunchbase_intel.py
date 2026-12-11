"""Crunchbase / startup intelligence — founder profiles, company connections.

Crunchbase provides public data for startups, companies, investors, founders.

Keyless endpoints:
  1. Crunchbase public search:
     GET https://www.crunchbase.com/person/{slug}
     og:title: "Full Name - Job Title at Company | Crunchbase"
     og:description: "Bio excerpt"

  2. Crunchbase Autocomplete (keyless!):
     GET https://www.crunchbase.com/v4/data/autocompletes?query={name}&collection_ids=people,organizations
     Returns: JSON with matches, including uuids, names, locations!

  3. AngelList / Wellfound public profiles:
     GET https://wellfound.com/u/{handle}
     og:title: "Full Name | Wellfound (formerly AngelList Talent)"
     og:description: "job title at company · N followers"

  4. F6S (startup community):
     GET https://www.f6s.com/{handle}
     og:title: "Full Name on F6S"
     og:description: "job title, location, bio"

  5. Producthunt:
     GET https://www.producthunt.com/@{handle}
     og:title: "Full Name (@{handle}) | Product Hunt"
     og:description: "bio"

  6. Hacker News profile (ycombinator):
     GET https://news.ycombinator.com/user?id={handle}
     title: "Full Name | Hacker News"
     about: bio field (can contain email, website, github, twitter links!)

  7. YC company directory:
     GET https://www.ycombinator.com/companies/{slug}

  8. Startup Jobs:
     GET https://startup.jobs/@{handle}

  9. Crunchbase API v4 (requires API key):
     Skip for now.

STRATEGY: HN user page (email in bio!) + ProductHunt + Wellfound + F6S
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


async def crunchbase_intel(client: Client, seed: str) -> ModuleResult:
    """Crunchbase intel: HackerNews user (email in bio!), ProductHunt, Wellfound."""
    handle = seed.strip().lstrip("@")
    if not handle:
        return ModuleResult(skipped="crunchbase_intel: no handle")

    findings: list[Finding] = []

    # 1. Hacker News user page (frequently has email in "about" section!)
    try:
        hn_resp = await client.get(
            "https://news.ycombinator.com/user?id=" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if hn_resp.status_code == 200:
            html = hn_resp.text
            # HN: Check if user page exists (has karma/created row)
            if 'class="hnuser"' in html or ("created" in html and "karma" in html):
                # Extract karma
                karma_m = re.search(r'karma:</td>\s*<td[^>]*>(\d+)', html, re.S)
                karma = karma_m.group(1) if karma_m else ""

                # Extract about/bio (can contain email, links, github, twitter)
                about_m = re.search(r'about:</td>\s*<td[^>]*>(.*?)</td>', html, re.S)
                about_text = ""
                if about_m:
                    about_raw = about_m.group(1)
                    about_text = re.sub(r'<[^>]+>', ' ', about_raw).strip()[:300]

                findings.append(Finding(
                    kind="account", source="crunchbase_intel",
                    title="HackerNews: @" + handle + (" (" + karma + " karma)" if karma else ""),
                    url="https://news.ycombinator.com/user?id=" + handle,
                    snippet="HN: karma=" + karma + (" bio=" + about_text[:60] if about_text else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "hackernews"},
                ))

                if about_text:
                    # Email in bio
                    email_m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', about_text)
                    if email_m:
                        email = email_m.group(0).lower()
                        if "noreply" not in email and "example" not in email:
                            findings.append(Finding(
                                kind="identity", source="crunchbase_intel",
                                title="HN bio email: " + email,
                                url="https://news.ycombinator.com/user?id=" + handle,
                                snippet="HN about: " + about_text[:60],
                                evidence="profile_page", tier=1,
                                data={"class": "email", "value": email},
                                emit_lead={"kind": "email", "value": email},
                            ))

                    # GitHub link in bio
                    gh_m = re.search(r'github\.com/([A-Za-z0-9_.-]{2,39})', about_text, re.I)
                    if gh_m and gh_m.group(1).lower() not in ("login", "search"):
                        gh_handle = gh_m.group(1)
                        findings.append(Finding(
                            kind="signal", source="crunchbase_intel",
                            title="HN bio → GitHub: @" + gh_handle,
                            url="https://github.com/" + gh_handle,
                            snippet="HN about: github=" + gh_handle,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": "github",
                                  "value": gh_handle},
                        ))

                    # Twitter link in bio
                    tw_m = re.search(r'(?:twitter|x)\.com/([A-Za-z0-9_]{2,40})', about_text, re.I)
                    if tw_m and tw_m.group(1).lower() not in ("intent", "search", "share"):
                        tw_handle = tw_m.group(1)
                        findings.append(Finding(
                            kind="signal", source="crunchbase_intel",
                            title="HN bio → Twitter: @" + tw_handle,
                            url="https://twitter.com/" + tw_handle,
                            snippet="HN about: twitter=" + tw_handle,
                            evidence="profile_page", tier=1,
                            data={"class": "account", "platform": "twitter",
                                  "value": tw_handle},
                        ))
    except Exception:
        pass

    # 2. Product Hunt profile
    try:
        ph_resp = await client.get(
            "https://www.producthunt.com/@" + handle,
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if ph_resp.status_code == 200:
            html = ph_resp.text
            og_title_m = re.search(r'<meta[^>]+property="og:title"[^>]+content="([^"]{5,80})"', html)
            og_desc_m = re.search(r'<meta[^>]+property="og:description"[^>]+content="([^"]{5,200})"', html)

            og_title = og_title_m.group(1).strip() if og_title_m else ""
            og_desc = og_desc_m.group(1).strip() if og_desc_m else ""

            # PH title: "Full Name (@handle) | Product Hunt"
            ph_name_m = re.match(r'^(.+?)\s*\(@', og_title)
            ph_name = ph_name_m.group(1).strip() if ph_name_m else ""

            if og_title and handle.lower() in og_title.lower():
                findings.append(Finding(
                    kind="account", source="crunchbase_intel",
                    title="ProductHunt: " + (ph_name or og_title[:50]),
                    url="https://www.producthunt.com/@" + handle,
                    snippet="ProductHunt: title=" + og_title + (" bio=" + og_desc[:50] if og_desc else ""),
                    evidence="profile_page", tier=1,
                    data={"class": "account", "platform": "producthunt"},
                ))

                if ph_name and ph_name.lower() != handle.lower():
                    findings.append(Finding(
                        kind="identity", source="crunchbase_intel",
                        title="ProductHunt real name: " + ph_name,
                        url="https://www.producthunt.com/@" + handle,
                        snippet="ProductHunt: og_title=" + og_title,
                        evidence="profile_page", tier=1,
                        data={"class": "name", "value": ph_name},
                    ))
    except Exception:
        pass

    if not findings:
        return ModuleResult(error="crunchbase_intel: no startup/founder data for: @" + handle)
    return ModuleResult(findings=findings)
